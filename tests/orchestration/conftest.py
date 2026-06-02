from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from models.assignment import AssignmentBatchResult, AssignmentDecision, SelectionMetadata
from models.evaluation.results import (
    AssignmentConfidenceResult,
    ContextRelevanceResult,
    EvaluationResult,
    RetrievalPrecisionResult,
    SprintBalanceResult,
    WorkloadDistributionResult,
)
from models.retrieval import (
    RetrievalBatchResult,
    RetrievalCandidate,
    RetrievalMetadata,
    TaskRetrievalResult,
)
from models.sprint_model import EpicPlan, PlannerOutput, SprintPlan, TaskPlan
from models.validation.results import ValidationResult, ValidationSummary, ValidationWarning
from models.workspace.clarification import ClarificationArtifact
from models.workspace.workspace_state_schema import (
    ReasoningEventSchema,
    SprintPlanSchema,
    WorkspaceMetadataSchema,
    WorkspaceStateSchema,
    WorkspaceStatusSchema,
)


@pytest.fixture
def mock_clarification_artifact() -> ClarificationArtifact:
    return ClarificationArtifact(has_gaps=False)


@pytest.fixture
def mock_planner_output() -> PlannerOutput:
    return PlannerOutput(
        epics=[
            EpicPlan(
                id="epic-1",
                title="Planning Workspace",
                description="Build the planning workspace.",
            )
        ],
        tasks=[
            TaskPlan(
                id="task-1",
                epic_id="epic-1",
                title="Build API",
                description="Implement FastAPI orchestration endpoint.",
                priority="high",
                dependencies=[],
                story_points=3,
                sprint_id="sprint-1",
            ),
            TaskPlan(
                id="task-2",
                epic_id="epic-1",
                title="Build UI",
                description="Render generated sprint workspace.",
                priority="medium",
                dependencies=["task-1"],
                story_points=5,
                sprint_id="sprint-1",
            ),
            TaskPlan(
                id="task-3",
                epic_id="epic-1",
                title="QA validation",
                description="Validate planning warnings.",
                priority="medium",
                dependencies=["task-2"],
                story_points=2,
                sprint_id="sprint-2",
            ),
            TaskPlan(
                id="task-4",
                epic_id="epic-1",
                title="Trello export prep",
                description="Prepare export-ready metadata.",
                priority="low",
                dependencies=["task-3"],
                story_points=3,
                sprint_id="sprint-2",
            ),
        ],
        sprints=[
            SprintPlan(
                id="sprint-1",
                title="Sprint 1",
                goal="Create pipeline foundations",
                start_date="2026-06-03",
                end_date="2026-06-17",
            ),
            SprintPlan(
                id="sprint-2",
                title="Sprint 2",
                goal="Harden generated workspace",
                start_date="2026-06-18",
                end_date="2026-07-02",
            ),
        ],
    )


@pytest.fixture
def mock_retrieval_batch(mock_planner_output: PlannerOutput) -> RetrievalBatchResult:
    results = []
    for task in mock_planner_output.tasks:
        results.append(
            TaskRetrievalResult(
                task_id=task.id,
                query_used=f"{task.title} {task.description}",
                candidates=[
                    RetrievalCandidate(
                        employee_id="emp-1",
                        name="Ada",
                        role="Engineer",
                        skills=["fastapi", "react", "qa"],
                        availability="high",
                        experience=5,
                        semantic_score=0.8,
                        skill_overlap_score=0.7,
                        combined_score=0.9,
                        metadata={"historical_fit": 0.7},
                    )
                ],
                retrieval_metadata=RetrievalMetadata(
                    top_k_requested=5,
                    top_k_returned=1,
                    filters_applied={},
                    collection_name="employees",
                ),
            )
        )
    return RetrievalBatchResult(
        results=results,
        total_tasks=len(results),
        successful_retrievals=len(results),
        failed_task_ids=[],
    )


@pytest.fixture
def mock_assignment_batch(mock_planner_output: PlannerOutput) -> AssignmentBatchResult:
    assignments = [
        AssignmentDecision(
            task_id=task.id,
            assignee="emp-1",
            reasoning_summary="Strong match for the task.",
            selection_metadata=SelectionMetadata(
                selection_method="deterministic",
                candidates_evaluated=1,
                top_candidate_score=0.9,
                score_margin=0.2,
                llm_used=False,
            ),
        )
        for task in mock_planner_output.tasks
    ]
    return AssignmentBatchResult(
        assignments=assignments,
        total_tasks=len(assignments),
        successful_assignments=len(assignments),
        failed_task_ids=[],
    )


@pytest.fixture
def mock_evaluation_result() -> EvaluationResult:
    return EvaluationResult(
        context_relevance=ContextRelevanceResult(
            score=0.8,
            per_task_scores={"task-1": 0.8},
            tasks_evaluated=4,
            mean_semantic_score=0.8,
        ),
        assignment_confidence=AssignmentConfidenceResult(
            score=0.82,
            per_task_scores={
                "task-1": 0.91,
                "task-2": 0.86,
                "task-3": 0.79,
                "task-4": 0.72,
            },
            skill_match_contribution=0.2,
            retrieval_score_contribution=0.3,
            workload_balance_contribution=0.2,
            historical_fit_contribution=0.1,
        ),
        retrieval_precision=RetrievalPrecisionResult(
            score=0.75,
            relevant_chunks=3,
            retrieved_chunks=4,
        ),
        sprint_balance=SprintBalanceResult(
            score=88.0,
            per_sprint_points={"sprint-1": 8, "sprint-2": 5},
            max_points=8,
            min_points=5,
            mean_points=6.5,
        ),
        workload_distribution=WorkloadDistributionResult(
            score=0.7,
            per_employee_points={"emp-1": 13},
            mean_points=13.0,
            std_dev=0.0,
        ),
    )


@pytest.fixture
def mock_validation_result() -> ValidationResult:
    return ValidationResult(
        warnings=[],
        summary=ValidationSummary(
            total_warnings=0,
            has_critical=False,
            rules_passed=["MissingDependencyRule"],
            rules_failed=[],
        ),
    )


@pytest.fixture
def mock_validation_result_with_warning() -> ValidationResult:
    return ValidationResult(
        warnings=[
            ValidationWarning(
                type="LOW_CONFIDENCE_ASSIGNMENT",
                message="Task assignment confidence is below threshold.",
            )
        ],
        summary=ValidationSummary(
            total_warnings=1,
            has_critical=False,
            rules_passed=[],
            rules_failed=["LowConfidenceAssignmentRule"],
        ),
    )


@pytest.fixture
def mock_workspace_schema() -> WorkspaceStateSchema:
    return WorkspaceStateSchema(
        workspace_id="workspace-fixed",
        metadata=WorkspaceMetadataSchema(workspace_id="workspace-fixed"),
        plan=SprintPlanSchema(project_name="TaskForge Plan"),
        reasoning=[
            ReasoningEventSchema(
                timestamp="2026-06-02T00:00:00Z",
                event_type="ANALYSIS",
                title="Transcript Analysis",
                summary="Clarification complete. 0 gap(s) detected.",
            )
        ],
        status=WorkspaceStatusSchema(phase="complete"),
    )


@pytest.fixture
def mock_llm_service() -> MagicMock:
    return MagicMock()


@pytest.fixture
def mock_storage_service() -> MagicMock:
    return MagicMock()
