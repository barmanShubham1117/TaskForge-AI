from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional
from uuid import uuid4

from agents.assigner_agent import AssignerAgent
from agents.planner_agent import PlannerAgent
from agents.clarification import run_clarification
from app.orchestration.workspace_assembler import WorkspaceAssembler
from app.streaming.stage_progress import get_stage_progress
from models.assignment import AssignmentBatchResult
from models.evaluation.inputs import EvaluationInput
from models.evaluation.results import EvaluationResult
from models.retrieval import RetrievalBatchResult, RetrievalMetadata, TaskRetrievalResult
from models.sprint_model import PlannerOutput, TaskPlan
from models.validation.inputs import ValidationInput
from models.validation.results import ValidationResult
from models.workspace.clarification import ClarificationArtifact
from models.workspace.evaluation import EvaluationSummary
from models.workspace.sprint import Sprint, SprintPlan
from models.workspace.task import Task
from models.workspace.workspace_state_schema import ReasoningEventSchema, WorkspaceStateSchema
from rag.retrieval.query_builder import extract_profile_terms
from rag.retrieval.retrieval_pipeline import TaskRetrieverPipeline
from services.evaluation.evaluation_service import EvaluationService
from services.validation.validation_engine import ValidationEngine
from services.workspace.repository import WorkspacePersistenceError
from services.workspace.storage_service import WorkspaceStorageService
from utils.logger import get_logger

logger = get_logger(__name__)

StreamEventSink = Callable[[str, Dict[str, Any], Optional[str]], Any]

PIPELINE_ERROR_CODES = {
    "PLANNER_OUTPUT_EMPTY": "No tasks or sprints returned.",
    "RETRIEVAL_TOTAL_FAILURE": "Employee retrieval failed for all tasks.",
    "ASSIGNMENT_COUNT_MISMATCH": "Assignment count does not match task count.",
    "WORKSPACE_PERSISTENCE_FAILED": "Workspace persistence failed.",
    "PIPELINE_UNEXPECTED_ERROR": "Uncaught exception from a pipeline module.",
}


class PipelineError(Exception):
    """Base exception for orchestration pipeline errors."""

    def __init__(
        self,
        detail: str,
        code: str = "PIPELINE_UNEXPECTED_ERROR",
        stage: str = "unknown",
    ) -> None:
        super().__init__(detail)
        self.detail = detail
        self.code = code
        self.stage = stage


class PipelineStageError(PipelineError):
    """Raised when a stage output fails a validation checkpoint."""

    def __init__(self, stage: str, code: str, detail: str) -> None:
        super().__init__(detail=detail, code=code, stage=stage)


class PlannerPipelineOrchestrator:
    """Coordinate the deterministic Phase 2 planner pipeline."""

    def __init__(
        self,
        llm_service,
        storage_service: WorkspaceStorageService,
    ) -> None:
        self.llm_service = llm_service
        self.storage_service = storage_service
        self.planner_agent = PlannerAgent()
        self.retriever = TaskRetrieverPipeline()
        self.assigner = AssignerAgent(llm_service)
        self.evaluation_service = EvaluationService()
        self.validation_engine = ValidationEngine()
        self.assembler = WorkspaceAssembler()

    def run(
        self,
        transcript: str,
        event_sink: StreamEventSink | None = None,
    ) -> WorkspaceStateSchema:
        workspace_id = str(uuid4())
        reasoning_events: list[ReasoningEventSchema] = []
        stage = "start"
        logger.info("Pipeline started - workspace_id=%s", workspace_id)
        self._emit(
            event_sink,
            "workflow.started",
            {"workspace_id": workspace_id, "transcript_received": True},
            workspace_id,
        )

        try:
            stage = "clarification"
            self._emit_stage_started(event_sink, workspace_id, stage)
            clarification_artifact = self._run_clarification(transcript)
            self._append_reasoning_event(
                reasoning_events=reasoning_events,
                event_sink=event_sink,
                workspace_id=workspace_id,
                event_type="ANALYSIS",
                title="Transcript Analysis",
                summary=(
                    "Clarification complete. "
                    f"{len(clarification_artifact.missing_fields)} gap(s) detected."
                ),
            )
            self._emit_stage_completed(event_sink, workspace_id, stage)
            self._log_stage_complete(stage, workspace_id)

            stage = "planner"
            self._emit_stage_started(event_sink, workspace_id, stage)
            planner_output = self.planner_agent.generate_plan(
                transcript,
                clarification_artifact,
            )
            try:
                self._validate_planner_output(planner_output)
            except PipelineStageError as error:
                self._emit_checkpoint_failed(event_sink, workspace_id, error)
                raise
            self._emit_checkpoint_passed(
                event_sink,
                workspace_id,
                stage,
                "PLANNER_OUTPUT_VALID",
                "Planner output includes tasks and sprints.",
            )
            self._append_reasoning_event(
                reasoning_events=reasoning_events,
                event_sink=event_sink,
                workspace_id=workspace_id,
                event_type="PLANNING",
                title="Sprint Plan Generated",
                summary=(
                    f"Generated {len(planner_output.sprints)} sprints "
                    f"with {len(planner_output.tasks)} tasks."
                ),
            )
            self._emit_stage_completed(event_sink, workspace_id, stage)
            self._log_stage_complete(stage, workspace_id)

            stage = "retrieval"
            self._emit_stage_started(event_sink, workspace_id, stage)
            retrieval_batch = self.retriever.retrieve_for_tasks(planner_output.tasks)
            try:
                self._validate_retrieval_output(retrieval_batch)
            except PipelineStageError as error:
                self._emit_checkpoint_failed(event_sink, workspace_id, error)
                raise
            self._emit_checkpoint_passed(
                event_sink,
                workspace_id,
                stage,
                "RETRIEVAL_OUTPUT_VALID",
                "Employee retrieval returned at least one successful result.",
            )
            self._append_reasoning_event(
                reasoning_events=reasoning_events,
                event_sink=event_sink,
                workspace_id=workspace_id,
                event_type="RETRIEVAL",
                title="Employee Candidates Retrieved",
                summary=(
                    "Retrieved candidates for "
                    f"{retrieval_batch.successful_retrievals}/"
                    f"{retrieval_batch.total_tasks} tasks."
                ),
            )
            self._emit_stage_completed(event_sink, workspace_id, stage)
            self._log_stage_complete(stage, workspace_id)

            stage = "assignment"
            self._emit_stage_started(event_sink, workspace_id, stage)
            retrieval_results = self._complete_retrieval_results(
                tasks=planner_output.tasks,
                retrieval_batch=retrieval_batch,
            )
            assignment_batch = self.assigner.assign_batch(retrieval_results)
            try:
                self._validate_assignment_output(
                    assignment_batch=assignment_batch,
                    tasks=planner_output.tasks,
                )
            except PipelineStageError as error:
                self._emit_checkpoint_failed(event_sink, workspace_id, error)
                raise
            self._emit_checkpoint_passed(
                event_sink,
                workspace_id,
                stage,
                "ASSIGNMENT_OUTPUT_VALID",
                "Assignment output count matches planner task count.",
            )
            unassigned_count = sum(
                1
                for assignment in assignment_batch.assignments
                if assignment.assignee == "UNASSIGNED"
            )
            self._append_reasoning_event(
                reasoning_events=reasoning_events,
                event_sink=event_sink,
                workspace_id=workspace_id,
                event_type="ASSIGNMENT",
                title="Tasks Assigned",
                summary=(
                    f"Assigned {len(assignment_batch.assignments)} tasks. "
                    f"{unassigned_count} unassigned."
                ),
            )
            self._emit_stage_completed(event_sink, workspace_id, stage)
            self._log_stage_complete(stage, workspace_id)

            sprint_plan = self._build_workspace_sprint_plan(
                planner_output=planner_output,
                assignment_batch=assignment_batch,
            )

            stage = "evaluation"
            self._emit_stage_started(event_sink, workspace_id, stage)
            evaluation_result = self.evaluation_service.evaluate(
                EvaluationInput(
                    sprint_plan=sprint_plan,
                    retrieval_results=retrieval_results,
                    assignment_results=assignment_batch,
                    employee_story_points=self._compute_employee_points(
                        sprint_plan,
                        assignment_batch,
                    ),
                    task_skills=self._extract_task_skills(planner_output),
                    employee_skills=self._extract_employee_skills(retrieval_batch),
                )
            )
            self._append_reasoning_event(
                reasoning_events=reasoning_events,
                event_sink=event_sink,
                workspace_id=workspace_id,
                event_type="EVALUATION",
                title="Plan Evaluated",
                summary=(
                    "Assignment confidence: "
                    f"{evaluation_result.assignment_confidence.score:.0%}. "
                    "Sprint balance: "
                    f"{evaluation_result.sprint_balance.score:.0f}/100."
                ),
            )
            self._emit_stage_completed(event_sink, workspace_id, stage)
            self._log_stage_complete(stage, workspace_id)

            stage = "validation"
            self._emit_stage_started(event_sink, workspace_id, stage)
            evaluation_summary = _evaluation_summary(evaluation_result)
            validation_result = self.validation_engine.validate(
                ValidationInput(
                    sprint_plan=sprint_plan,
                    evaluation=evaluation_summary,
                    per_task_confidence=evaluation_result.assignment_confidence.per_task_scores,
                )
            )
            self._append_reasoning_event(
                reasoning_events=reasoning_events,
                event_sink=event_sink,
                workspace_id=workspace_id,
                event_type="VALIDATION",
                title="Validation Complete",
                summary=f"{len(validation_result.warnings)} warning(s) detected.",
            )
            self._emit_stage_completed(event_sink, workspace_id, stage)
            self._log_stage_complete(stage, workspace_id)

            stage = "assembly"
            self._emit_stage_started(event_sink, workspace_id, stage)
            workspace = self.assembler.assemble(
                workspace_id=workspace_id,
                transcript=transcript,
                clarification_artifact=clarification_artifact,
                planner_output=planner_output,
                assignment_batch=assignment_batch,
                evaluation_result=evaluation_result,
                validation_result=validation_result,
                reasoning_events=reasoning_events,
            )
            self._emit_stage_completed(event_sink, workspace_id, stage)
            self._emit(
                event_sink,
                "workspace.assembled",
                {"workspace_id": workspace_id, "status": "assembled"},
                workspace_id,
            )
            self._log_stage_complete(stage, workspace_id)

            stage = "persistence"
            self._emit_stage_started(event_sink, workspace_id, stage)
            try:
                self.storage_service.save_workspace(workspace)
            except WorkspacePersistenceError as error:
                logger.error(
                    "Workspace persistence failed - workspace_id=%s error=%s",
                    workspace_id,
                    error,
                    exc_info=True,
                )
                stage_error = PipelineStageError(
                    stage="persistence",
                    code="WORKSPACE_PERSISTENCE_FAILED",
                    detail="Workspace was generated but could not be persisted.",
                )
                self._emit_checkpoint_failed(event_sink, workspace_id, stage_error)
                raise stage_error from error
            self._emit_stage_completed(event_sink, workspace_id, stage)
            self._emit(
                event_sink,
                "workspace.persisted",
                {"workspace_id": workspace_id, "status": "persisted"},
                workspace_id,
            )
            logger.info("Workspace persisted - workspace_id=%s", workspace_id)
            self._emit(
                event_sink,
                "workspace.updated",
                {"workspace": workspace.model_dump(mode="json")},
                workspace_id,
            )
            self._emit(
                event_sink,
                "workflow.completed",
                {
                    "workspace_id": workspace_id,
                    "progress": get_stage_progress("", "workflow.completed"),
                },
                workspace_id,
            )
            logger.info("Pipeline complete - workspace_id=%s", workspace_id)
            return workspace
        except PipelineStageError as error:
            self._emit(
                event_sink,
                "workflow.failed",
                {
                    "workspace_id": workspace_id,
                    "stage": error.stage,
                    "code": error.code,
                    "message": error.detail,
                },
                workspace_id,
            )
            raise
        except Exception as error:
            logger.error("Stage failed - stage=%s error=%s", stage, error, exc_info=True)
            self._emit(
                event_sink,
                "workflow.failed",
                {
                    "workspace_id": workspace_id,
                    "stage": stage,
                    "code": "PIPELINE_UNEXPECTED_ERROR",
                    "message": f"Pipeline failed during {stage}.",
                },
                workspace_id,
            )
            raise PipelineError(
                detail=f"Pipeline failed during {stage}.",
                stage=stage,
            ) from error

    def _run_clarification(self, transcript: str) -> ClarificationArtifact:
        try:
            return run_clarification(transcript)
        except Exception as error:  # noqa: BLE001
            logger.error("Clarification failed: %s. Using empty artifact.", error)
            return ClarificationArtifact()

    def _validate_planner_output(self, planner_output: PlannerOutput | None) -> None:
        if (
            planner_output is None
            or not planner_output.tasks
            or not planner_output.sprints
        ):
            logger.warning("Checkpoint warning - stage=planner code=PLANNER_OUTPUT_EMPTY")
            raise PipelineStageError(
                stage="planner",
                code="PLANNER_OUTPUT_EMPTY",
                detail="Planner output must include at least one task and one sprint.",
            )

    def _validate_retrieval_output(
        self,
        retrieval_batch: RetrievalBatchResult | None,
    ) -> None:
        if retrieval_batch is None or (
            retrieval_batch.total_tasks > 0
            and retrieval_batch.successful_retrievals == 0
        ):
            logger.warning(
                "Checkpoint warning - stage=retrieval code=RETRIEVAL_TOTAL_FAILURE"
            )
            raise PipelineStageError(
                stage="retrieval",
                code="RETRIEVAL_TOTAL_FAILURE",
                detail="Employee retrieval failed for all planner tasks.",
            )

    def _validate_assignment_output(
        self,
        assignment_batch: AssignmentBatchResult | None,
        tasks: list[TaskPlan],
    ) -> None:
        if assignment_batch is None or len(assignment_batch.assignments) != len(tasks):
            logger.warning(
                "Checkpoint warning - stage=assignment code=ASSIGNMENT_COUNT_MISMATCH"
            )
            raise PipelineStageError(
                stage="assignment",
                code="ASSIGNMENT_COUNT_MISMATCH",
                detail="Assignment output count does not match planner task count.",
            )

    def _build_workspace_sprint_plan(
        self,
        planner_output: PlannerOutput,
        assignment_batch: AssignmentBatchResult,
    ) -> SprintPlan:
        assignments_by_task = {
            assignment.task_id: assignment
            for assignment in assignment_batch.assignments
        }
        tasks_by_sprint: dict[str, list[Task]] = {
            sprint.id: [] for sprint in planner_output.sprints
        }
        for task in planner_output.tasks:
            assignment = assignments_by_task.get(task.id)
            tasks_by_sprint.setdefault(task.sprint_id, []).append(
                Task(
                    task_id=task.id,
                    title=task.title,
                    description=task.description,
                    assignee=assignment.assignee if assignment else None,
                    priority=task.priority,
                    story_points=task.story_points,
                    dependencies=task.dependencies,
                    reasoning_summary=assignment.reasoning_summary if assignment else "",
                )
            )

        return SprintPlan(
            project_name="TaskForge Plan",
            sprints=[
                Sprint(
                    sprint_id=sprint.id,
                    title=sprint.title,
                    goal=sprint.goal,
                    start_date=sprint.start_date,
                    end_date=sprint.end_date,
                    tasks=tasks_by_sprint.get(sprint.id, []),
                )
                for sprint in planner_output.sprints
            ],
        )

    def _complete_retrieval_results(
        self,
        tasks: list[TaskPlan],
        retrieval_batch: RetrievalBatchResult,
    ) -> list[TaskRetrievalResult]:
        results_by_task = {
            result.task_id: result
            for result in retrieval_batch.results
        }
        return [
            results_by_task.get(task.id) or self._empty_retrieval_result(task)
            for task in tasks
        ]

    def _empty_retrieval_result(self, task: TaskPlan) -> TaskRetrievalResult:
        return TaskRetrievalResult(
            task_id=task.id,
            query_used=" ".join(
                value
                for value in [task.title, task.description, task.epic_id]
                if value
            ),
            candidates=[],
            retrieval_metadata=RetrievalMetadata(
                top_k_requested=0,
                top_k_returned=0,
                filters_applied={},
                collection_name="employees",
            ),
        )

    def _compute_employee_points(
        self,
        sprint_plan: SprintPlan,
        assignment_batch: AssignmentBatchResult,
    ) -> Dict[str, int]:
        task_points = {
            task.task_id: int(task.story_points or 0)
            for sprint in sprint_plan.sprints
            for task in sprint.tasks
        }
        employee_points: dict[str, int] = {}
        for assignment in assignment_batch.assignments:
            employee_points[assignment.assignee] = (
                employee_points.get(assignment.assignee, 0)
                + task_points.get(assignment.task_id, 0)
            )
        return employee_points

    def _extract_task_skills(
        self,
        planner_output: PlannerOutput,
    ) -> Dict[str, List[str]]:
        return {
            task.id: extract_profile_terms(
                " ".join([task.title, task.description, task.epic_id])
            )
            for task in planner_output.tasks
        }

    def _extract_employee_skills(
        self,
        retrieval_batch: RetrievalBatchResult,
    ) -> Dict[str, List[str]]:
        employee_skills: dict[str, list[str]] = {}
        for result in retrieval_batch.results:
            for candidate in result.candidates:
                employee_skills.setdefault(candidate.employee_id, [])
                profile_terms = extract_profile_terms(
                    " ".join(
                        [
                            " ".join(candidate.skills),
                            candidate.role,
                            str(candidate.metadata.get("additional_info", "")),
                        ]
                    )
                )
                for term in profile_terms:
                    if term not in employee_skills[candidate.employee_id]:
                        employee_skills[candidate.employee_id].append(term)
        return employee_skills

    def _log_stage_complete(self, stage_name: str, workspace_id: str) -> None:
        logger.info(
            "Stage complete - stage=%s workspace_id=%s",
            stage_name,
            workspace_id,
        )

    def _append_reasoning_event(
        self,
        reasoning_events: list[ReasoningEventSchema],
        event_sink: StreamEventSink | None,
        workspace_id: str,
        event_type: str,
        title: str,
        summary: str,
    ) -> None:
        event = _reasoning_event(
            event_type=event_type,
            title=title,
            summary=summary,
        )
        reasoning_events.append(event)
        self._emit(
            event_sink,
            "reasoning.generated",
            {
                "workspace_id": workspace_id,
                "reasoning": event.model_dump(mode="json"),
            },
            workspace_id,
        )

    def _emit_stage_started(
        self,
        event_sink: StreamEventSink | None,
        workspace_id: str,
        stage: str,
    ) -> None:
        self._emit(
            event_sink,
            "stage.started",
            {
                "workspace_id": workspace_id,
                "stage": stage,
                "label": _stage_label(stage, "started"),
                "progress": get_stage_progress(stage, "started"),
            },
            workspace_id,
        )

    def _emit_stage_completed(
        self,
        event_sink: StreamEventSink | None,
        workspace_id: str,
        stage: str,
    ) -> None:
        self._emit(
            event_sink,
            "stage.completed",
            {
                "workspace_id": workspace_id,
                "stage": stage,
                "label": _stage_label(stage, "completed"),
                "progress": get_stage_progress(stage, "completed"),
            },
            workspace_id,
        )

    def _emit_checkpoint_passed(
        self,
        event_sink: StreamEventSink | None,
        workspace_id: str,
        stage: str,
        code: str,
        message: str,
    ) -> None:
        self._emit(
            event_sink,
            "checkpoint.passed",
            {
                "workspace_id": workspace_id,
                "stage": stage,
                "code": code,
                "status": "passed",
                "message": message,
            },
            workspace_id,
        )

    def _emit_checkpoint_failed(
        self,
        event_sink: StreamEventSink | None,
        workspace_id: str,
        error: PipelineStageError,
    ) -> None:
        self._emit(
            event_sink,
            "checkpoint.failed",
            {
                "workspace_id": workspace_id,
                "stage": error.stage,
                "code": error.code,
                "status": "failed",
                "message": error.detail,
            },
            workspace_id,
        )

    def _emit(
        self,
        event_sink: StreamEventSink | None,
        event: str,
        payload: dict[str, Any],
        workspace_id: str | None,
    ) -> None:
        if event_sink is not None:
            event_sink(event, payload, workspace_id)


def _reasoning_event(
    event_type: str,
    title: str,
    summary: str,
) -> ReasoningEventSchema:
    return ReasoningEventSchema(
        timestamp=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        event_type=event_type,
        title=title,
        summary=summary,
    )


def _evaluation_summary(evaluation_result: EvaluationResult) -> EvaluationSummary:
    return EvaluationSummary(
        context_relevance=evaluation_result.context_relevance.score,
        assignment_confidence=evaluation_result.assignment_confidence.score,
        retrieval_precision=evaluation_result.retrieval_precision.score,
        sprint_balance=evaluation_result.sprint_balance.score,
        workload_distribution=evaluation_result.workload_distribution.score,
    )


def _stage_label(stage: str, status: str) -> str:
    labels = {
        ("clarification", "started"): "Analyzing transcript",
        ("clarification", "completed"): "Transcript analysis complete",
        ("planner", "started"): "Generating sprint plan",
        ("planner", "completed"): "Sprint plan generated",
        ("retrieval", "started"): "Retrieving employee candidates",
        ("retrieval", "completed"): "Employee candidates retrieved",
        ("assignment", "started"): "Assigning tasks",
        ("assignment", "completed"): "Tasks assigned",
        ("evaluation", "started"): "Evaluating plan quality",
        ("evaluation", "completed"): "Plan evaluation complete",
        ("validation", "started"): "Validating planning risks",
        ("validation", "completed"): "Validation complete",
        ("assembly", "started"): "Assembling workspace",
        ("assembly", "completed"): "Workspace assembled",
        ("persistence", "started"): "Persisting workspace",
        ("persistence", "completed"): "Workspace persisted",
    }
    return labels.get((stage, status), stage)
