from __future__ import annotations

from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
from typing import Any, List

from models.assignment import AssignmentBatchResult, AssignmentDecision
from models.evaluation.results import EvaluationResult
from models.sprint_model import PlannerOutput, TaskPlan
from models.validation.results import ValidationResult, ValidationWarning
from models.workspace.clarification import ClarificationArtifact
from models.workspace.workspace_state_schema import (
    AssignmentSchema,
    EvaluationSummarySchema,
    ReasoningEventSchema,
    SprintPlanSchema,
    SprintSchema,
    TaskSchema,
    WarningSchema,
    WorkspaceMetadataSchema,
    WorkspaceStateSchema,
    WorkspaceStatusSchema,
)


class WorkspaceAssembler:
    """Convert pipeline outputs into a persistence-ready workspace schema."""

    def assemble(
        self,
        workspace_id: str,
        transcript: str,
        clarification_artifact: ClarificationArtifact,
        planner_output: PlannerOutput,
        assignment_batch: AssignmentBatchResult,
        evaluation_result: EvaluationResult,
        validation_result: ValidationResult,
        reasoning_events: List[ReasoningEventSchema],
    ) -> WorkspaceStateSchema:
        timestamp = _utc_now()
        return WorkspaceStateSchema(
            workspace_id=workspace_id,
            metadata=WorkspaceMetadataSchema(
                workspace_id=workspace_id,
                created_at=timestamp,
                updated_at=timestamp,
                clarification=_to_dict(clarification_artifact),
            ),
            transcript={"text": transcript},
            plan=self.build_sprint_plan_schema(
                planner_output=planner_output,
                assignment_batch=assignment_batch,
                evaluation_result=evaluation_result,
            ),
            assignments=self._build_assignments(assignment_batch),
            evaluation=self.build_evaluation_summary_schema(evaluation_result),
            warnings=self._build_warnings(validation_result.warnings),
            reasoning=reasoning_events,
            status=WorkspaceStatusSchema(phase="complete", last_updated=timestamp),
        )

    def build_sprint_plan_schema(
        self,
        planner_output: PlannerOutput,
        assignment_batch: AssignmentBatchResult,
        evaluation_result: EvaluationResult | None = None,
    ) -> SprintPlanSchema:
        assignments_by_task = {
            assignment.task_id: assignment
            for assignment in assignment_batch.assignments
        }
        per_task_confidence = (
            evaluation_result.assignment_confidence.per_task_scores
            if evaluation_result is not None
            else {}
        )

        tasks_by_sprint: dict[str, list[TaskSchema]] = {
            sprint.id: [] for sprint in planner_output.sprints
        }
        for task in planner_output.tasks:
            tasks_by_sprint.setdefault(task.sprint_id, []).append(
                self._build_task_schema(
                    task=task,
                    assignment=assignments_by_task.get(task.id),
                    confidence_score=per_task_confidence.get(task.id),
                )
            )

        return SprintPlanSchema(
            project_name="TaskForge Plan",
            sprints=[
                SprintSchema(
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

    def build_evaluation_summary_schema(
        self,
        evaluation_result: EvaluationResult,
    ) -> EvaluationSummarySchema:
        return EvaluationSummarySchema(
            context_relevance=evaluation_result.context_relevance.score,
            assignment_confidence=evaluation_result.assignment_confidence.score,
            retrieval_precision=evaluation_result.retrieval_precision.score,
            sprint_balance=evaluation_result.sprint_balance.score,
            workload_distribution=evaluation_result.workload_distribution.score,
        )

    def _build_task_schema(
        self,
        task: TaskPlan,
        assignment: AssignmentDecision | None,
        confidence_score: float | None,
    ) -> TaskSchema:
        selection_score = (
            assignment.selection_metadata.top_candidate_score
            if assignment is not None
            else 0.0
        )
        return TaskSchema(
            task_id=task.id,
            title=task.title,
            description=task.description,
            assignee=assignment.assignee if assignment is not None else None,
            priority=task.priority,
            story_points=task.story_points,
            dependencies=task.dependencies,
            reasoning_summary=assignment.reasoning_summary if assignment is not None else "",
            confidence_score=confidence_score if confidence_score is not None else selection_score,
        )

    def _build_assignments(
        self,
        assignment_batch: AssignmentBatchResult,
    ) -> list[AssignmentSchema]:
        return [
            AssignmentSchema(
                task_id=assignment.task_id,
                employee_id=assignment.assignee,
                reasoning=assignment.reasoning_summary,
            )
            for assignment in assignment_batch.assignments
        ]

    def _build_warnings(
        self,
        warnings: list[ValidationWarning],
    ) -> list[WarningSchema]:
        return [
            WarningSchema(
                warning_id=f"warning-{index}",
                code=warning.type,
                severity=_warning_severity(warning),
                message=warning.message,
            )
            for index, warning in enumerate(warnings, start=1)
        ]


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _to_dict(value: Any) -> dict[str, Any]:
    if value is None:
        return {}
    if is_dataclass(value):
        return asdict(value)
    if isinstance(value, dict):
        return value
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")
    return {}


def _warning_severity(warning: ValidationWarning) -> str:
    if warning.type in {"SPRINT_OVERLOAD", "MISSING_DEPENDENCY"}:
        return "critical"
    return "warning"
