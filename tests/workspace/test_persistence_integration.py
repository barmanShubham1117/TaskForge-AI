import sqlite3
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from app.orchestration.planner_pipeline import (
    PipelineStageError,
    PlannerPipelineOrchestrator,
)
from app.orchestration.workspace_assembler import WorkspaceAssembler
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
from models.validation.results import ValidationResult, ValidationSummary
from models.workspace.clarification import ClarificationArtifact
from models.workspace.workspace_state_schema import WorkspaceStateSchema
from services.workspace.repository import WorkspacePersistenceError
from services.workspace.retrieval_service import WorkspaceRetrievalService
from services.workspace.sqlite_repository import SqliteWorkspaceRepository
from services.workspace.storage_service import WorkspaceStorageService


def test_saved_workspace_is_retrievable_by_id(
    integration_storage_service: WorkspaceStorageService,
    integration_retrieval_service: WorkspaceRetrievalService,
    populated_workspace_state: WorkspaceStateSchema,
):
    integration_storage_service.save_workspace(populated_workspace_state)

    loaded = integration_retrieval_service.get_workspace("ws-002")

    assert loaded is not None
    assert loaded.workspace_id == populated_workspace_state.workspace_id
    assert len(loaded.plan.sprints) == len(populated_workspace_state.plan.sprints)
    assert len(loaded.plan.sprints[0].tasks) == len(populated_workspace_state.plan.sprints[0].tasks)
    assert loaded.plan.sprints[0].tasks[0].assignee == "alice"


def test_workspace_survives_repository_reconstruction(
    tmp_path: Path,
    populated_workspace_state: WorkspaceStateSchema,
):
    db_path = tmp_path / "workspaces.db"
    first_repository = SqliteWorkspaceRepository(db_path=db_path)
    first_repository.save(populated_workspace_state)

    second_repository = SqliteWorkspaceRepository(db_path=db_path)
    loaded = second_repository.load("ws-002")

    assert loaded == populated_workspace_state


def test_multiple_workspaces_stored_and_retrieved_independently(
    sqlite_repo: SqliteWorkspaceRepository,
    minimal_workspace_state: WorkspaceStateSchema,
    populated_workspace_state: WorkspaceStateSchema,
):
    storage = WorkspaceStorageService(repository=sqlite_repo)
    retrieval = WorkspaceRetrievalService(repository=sqlite_repo)
    storage.save_workspace(minimal_workspace_state)
    storage.save_workspace(populated_workspace_state)

    first = retrieval.get_workspace("ws-001")
    second = retrieval.get_workspace("ws-002")

    assert first is not None
    assert second is not None
    assert first.workspace_id == "ws-001"
    assert first.plan.project_name == "Test Project"
    assert second.workspace_id == "ws-002"
    assert second.plan.project_name == "Auth Project"


def test_workspace_not_found_returns_none(
    integration_retrieval_service: WorkspaceRetrievalService,
):
    assert integration_retrieval_service.get_workspace("missing") is None


def test_corrupted_state_json_raises_persistence_error_on_load(tmp_path: Path):
    repository = SqliteWorkspaceRepository(db_path=tmp_path / "workspaces.db")
    _insert_workspace_row(tmp_path / "workspaces.db", "broken", "{")

    with pytest.raises(WorkspacePersistenceError):
        repository.load("broken")


def test_schema_mismatch_json_raises_persistence_error_on_load(tmp_path: Path):
    repository = SqliteWorkspaceRepository(db_path=tmp_path / "workspaces.db")
    _insert_workspace_row(tmp_path / "workspaces.db", "invalid", '{"workspace_id": "invalid"}')

    with pytest.raises(WorkspacePersistenceError):
        repository.load("invalid")


def test_pipeline_persistence_failure_raises_pipeline_stage_error():
    storage_service = MagicMock()
    storage_service.save_workspace.side_effect = WorkspacePersistenceError("disk full")
    orchestrator = _pipeline_orchestrator(storage_service)

    with patch(
        "app.orchestration.planner_pipeline.run_clarification",
        return_value=ClarificationArtifact(has_gaps=False),
    ):
        with pytest.raises(PipelineStageError) as error:
            orchestrator.run("Build the workspace.")

    assert error.value.stage == "persistence"
    assert error.value.code == "WORKSPACE_PERSISTENCE_FAILED"
    assert error.value.detail == "Workspace was generated but could not be persisted."


def test_pipeline_persistence_failure_does_not_return_workspace():
    storage_service = MagicMock()
    storage_service.save_workspace.side_effect = WorkspacePersistenceError("disk full")
    orchestrator = _pipeline_orchestrator(storage_service)

    with patch(
        "app.orchestration.planner_pipeline.run_clarification",
        return_value=ClarificationArtifact(has_gaps=False),
    ):
        with pytest.raises(PipelineStageError):
            result = orchestrator.run("Build the workspace.")

    assert "result" not in locals()


def test_startup_probe_passes_when_database_is_writable(tmp_path: Path):
    db_path = tmp_path / "workspaces.db"

    SqliteWorkspaceRepository(db_path=db_path)

    assert db_path.exists()


def test_startup_probe_raises_when_database_path_is_unavailable(tmp_path: Path):
    db_path = tmp_path / "workspaces.db"
    db_path.mkdir()

    with pytest.raises(WorkspacePersistenceError):
        SqliteWorkspaceRepository(db_path=db_path)


def _insert_workspace_row(db_path: Path, workspace_id: str, state_json: str) -> None:
    with sqlite3.connect(db_path) as connection:
        connection.execute(
            """
            INSERT INTO workspaces (
                workspace_id,
                state_json,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                workspace_id,
                state_json,
                "2026-06-02T00:00:00Z",
                "2026-06-02T00:00:00Z",
            ),
        )


def _pipeline_orchestrator(storage_service: MagicMock) -> PlannerPipelineOrchestrator:
    planner_output = _planner_output()
    retrieval_batch = _retrieval_batch(planner_output)
    assignment_batch = _assignment_batch(planner_output)

    orchestrator = PlannerPipelineOrchestrator.__new__(PlannerPipelineOrchestrator)
    orchestrator.llm_service = MagicMock()
    orchestrator.storage_service = storage_service
    orchestrator.planner_agent = MagicMock()
    orchestrator.planner_agent.generate_plan.return_value = planner_output
    orchestrator.retriever = MagicMock()
    orchestrator.retriever.retrieve_for_tasks.return_value = retrieval_batch
    orchestrator.assigner = MagicMock()
    orchestrator.assigner.assign_batch.return_value = assignment_batch
    orchestrator.evaluation_service = MagicMock()
    orchestrator.evaluation_service.evaluate.return_value = _evaluation_result()
    orchestrator.validation_engine = MagicMock()
    orchestrator.validation_engine.validate.return_value = _validation_result()
    orchestrator.assembler = WorkspaceAssembler()
    return orchestrator


def _planner_output() -> PlannerOutput:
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
            )
        ],
        sprints=[
            SprintPlan(
                id="sprint-1",
                title="Sprint 1",
                goal="Create pipeline foundations",
                start_date="2026-06-03",
                end_date="2026-06-17",
            )
        ],
    )


def _retrieval_batch(planner_output: PlannerOutput) -> RetrievalBatchResult:
    return RetrievalBatchResult(
        results=[
            TaskRetrievalResult(
                task_id=planner_output.tasks[0].id,
                query_used="Build API Implement FastAPI orchestration endpoint.",
                candidates=[
                    RetrievalCandidate(
                        employee_id="emp-1",
                        name="Ada",
                        role="Engineer",
                        skills=["fastapi"],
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
        ],
        total_tasks=1,
        successful_retrievals=1,
        failed_task_ids=[],
    )


def _assignment_batch(planner_output: PlannerOutput) -> AssignmentBatchResult:
    return AssignmentBatchResult(
        assignments=[
            AssignmentDecision(
                task_id=planner_output.tasks[0].id,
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
        ],
        total_tasks=1,
        successful_assignments=1,
        failed_task_ids=[],
    )


def _evaluation_result() -> EvaluationResult:
    return EvaluationResult(
        context_relevance=ContextRelevanceResult(
            score=0.8,
            per_task_scores={"task-1": 0.8},
            tasks_evaluated=1,
            mean_semantic_score=0.8,
        ),
        assignment_confidence=AssignmentConfidenceResult(
            score=0.82,
            per_task_scores={"task-1": 0.91},
            skill_match_contribution=0.2,
            retrieval_score_contribution=0.3,
            workload_balance_contribution=0.2,
            historical_fit_contribution=0.1,
        ),
        retrieval_precision=RetrievalPrecisionResult(
            score=0.75,
            relevant_chunks=1,
            retrieved_chunks=1,
        ),
        sprint_balance=SprintBalanceResult(
            score=88.0,
            per_sprint_points={"sprint-1": 3},
            max_points=3,
            min_points=3,
            mean_points=3.0,
        ),
        workload_distribution=WorkloadDistributionResult(
            score=0.7,
            per_employee_points={"emp-1": 3},
            mean_points=3.0,
            std_dev=0.0,
        ),
    )


def _validation_result() -> ValidationResult:
    return ValidationResult(
        warnings=[],
        summary=ValidationSummary(
            total_warnings=0,
            has_critical=False,
            rules_passed=[],
            rules_failed=[],
        ),
    )
