from __future__ import annotations

from models.assignment import AssignmentBatchResult, AssignmentDecision, SelectionMetadata
from models.evaluation.inputs import EvaluationInput
from models.evaluation.results import EvaluationResult
from models.retrieval import RetrievalMetadata, TaskRetrievalResult
from models.validation.inputs import ValidationInput
from models.validation.results import ValidationWarning
from models.workspace.evaluation import EvaluationSummary
from models.workspace.sprint import Sprint, SprintPlan
from models.workspace.task import Task
from models.workspace.workspace_state_schema import (
    EvaluationSummarySchema,
    SprintPlanSchema,
    WarningSchema,
    WorkspaceStateSchema,
)
from rag.retrieval.query_builder import extract_profile_terms


def to_sprint_plan(state: WorkspaceStateSchema) -> SprintPlan:
    return SprintPlan(
        project_name=state.plan.project_name,
        sprints=[
            Sprint(
                sprint_id=sprint.sprint_id,
                title=sprint.title,
                goal=sprint.goal,
                start_date=sprint.start_date,
                end_date=sprint.end_date,
                tasks=[
                    Task(
                        task_id=task.task_id,
                        title=task.title,
                        description=task.description,
                        assignee=task.assignee,
                        priority=task.priority,
                        story_points=task.story_points,
                        dependencies=list(task.dependencies),
                        reasoning_summary=task.reasoning_summary,
                        confidence_score=task.confidence_score,
                    )
                    for task in sprint.tasks
                ],
            )
            for sprint in state.plan.sprints
        ],
    )


def build_assignment_batch(state: WorkspaceStateSchema) -> AssignmentBatchResult:
    assignments = []
    for sprint in state.plan.sprints:
        for task in sprint.tasks:
            assignee = task.assignee or "UNASSIGNED"
            assignments.append(
                AssignmentDecision(
                    task_id=task.task_id,
                    assignee=assignee,
                    reasoning_summary=task.reasoning_summary,
                    selection_metadata=SelectionMetadata(
                        selection_method="workspace_state",
                        candidates_evaluated=0,
                        top_candidate_score=task.confidence_score,
                        score_margin=None,
                        llm_used=False,
                    ),
                )
            )
    return AssignmentBatchResult(
        assignments=assignments,
        total_tasks=len(assignments),
        successful_assignments=len(
            [assignment for assignment in assignments if assignment.assignee != "UNASSIGNED"]
        ),
        failed_task_ids=[
            assignment.task_id
            for assignment in assignments
            if assignment.assignee == "UNASSIGNED"
        ],
    )


def build_empty_retrieval_results(state: WorkspaceStateSchema) -> list[TaskRetrievalResult]:
    return [
        TaskRetrievalResult(
            task_id=task.task_id,
            query_used=" ".join([task.title, task.description]),
            candidates=[],
            retrieval_metadata=RetrievalMetadata(
                top_k_requested=0,
                top_k_returned=0,
                filters_applied={},
                collection_name="employees",
            ),
        )
        for sprint in state.plan.sprints
        for task in sprint.tasks
    ]


def build_employee_story_points(state: WorkspaceStateSchema) -> dict[str, int]:
    points: dict[str, int] = {}
    for sprint in state.plan.sprints:
        for task in sprint.tasks:
            assignee = task.assignee or "UNASSIGNED"
            points[assignee] = points.get(assignee, 0) + int(task.story_points or 0)
    return points


def build_task_skills(state: WorkspaceStateSchema) -> dict[str, list[str]]:
    return {
        task.task_id: extract_profile_terms(" ".join([task.title, task.description]))
        for sprint in state.plan.sprints
        for task in sprint.tasks
    }


def build_evaluation_input(state: WorkspaceStateSchema) -> EvaluationInput:
    return EvaluationInput(
        sprint_plan=to_sprint_plan(state),
        retrieval_results=build_empty_retrieval_results(state),
        assignment_results=build_assignment_batch(state),
        employee_story_points=build_employee_story_points(state),
        task_skills=build_task_skills(state),
        employee_skills={},
    )


def build_validation_input(
    state: WorkspaceStateSchema,
    evaluation_result: EvaluationResult | None = None,
) -> ValidationInput:
    evaluation = (
        EvaluationSummary(
            context_relevance=evaluation_result.context_relevance.score,
            assignment_confidence=evaluation_result.assignment_confidence.score,
            retrieval_precision=evaluation_result.retrieval_precision.score,
            sprint_balance=evaluation_result.sprint_balance.score,
            workload_distribution=evaluation_result.workload_distribution.score,
        )
        if evaluation_result is not None
        else EvaluationSummary(
            context_relevance=state.evaluation.context_relevance,
            assignment_confidence=state.evaluation.assignment_confidence,
            retrieval_precision=state.evaluation.retrieval_precision,
            sprint_balance=state.evaluation.sprint_balance,
            workload_distribution=state.evaluation.workload_distribution,
        )
    )
    return ValidationInput(
        sprint_plan=to_sprint_plan(state),
        evaluation=evaluation,
        per_task_confidence={
            task.task_id: task.confidence_score
            for sprint in state.plan.sprints
            for task in sprint.tasks
        },
    )


def evaluation_summary_schema(evaluation_result: EvaluationResult) -> EvaluationSummarySchema:
    return EvaluationSummarySchema(
        context_relevance=evaluation_result.context_relevance.score,
        assignment_confidence=evaluation_result.assignment_confidence.score,
        retrieval_precision=evaluation_result.retrieval_precision.score,
        sprint_balance=evaluation_result.sprint_balance.score,
        workload_distribution=evaluation_result.workload_distribution.score,
    )


def warning_schemas(warnings: list[ValidationWarning]) -> list[WarningSchema]:
    return [
        WarningSchema(
            warning_id=f"warning-{index}",
            code=warning.type,
            severity="critical" if warning.type in {"SPRINT_OVERLOAD", "MISSING_DEPENDENCY"} else "warning",
            message=warning.message,
        )
        for index, warning in enumerate(warnings, start=1)
    ]
