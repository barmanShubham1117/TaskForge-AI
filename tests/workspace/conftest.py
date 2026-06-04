from pathlib import Path

import pytest

from models.workspace.workspace_state_schema import (
    AssignmentSchema,
    EvaluationSummarySchema,
    OperationSchema,
    ReasoningEventSchema,
    RepairActionSchema,
    SprintPlanSchema,
    SprintSchema,
    TaskSchema,
    WarningSchema,
    WorkspaceMetadataSchema,
    WorkspaceStateSchema,
    WorkspaceStatusSchema,
)
from services.workspace.json_storage import JsonWorkspaceStorage
from services.workspace.retrieval_service import WorkspaceRetrievalService
from services.workspace.sqlite_repository import SqliteWorkspaceRepository
from services.workspace.storage_service import WorkspaceStorageService


@pytest.fixture
def minimal_workspace_state() -> WorkspaceStateSchema:
    return WorkspaceStateSchema(
        workspace_id="ws-001",
        metadata=WorkspaceMetadataSchema(workspace_id="ws-001"),
        plan=SprintPlanSchema(project_name="Test Project"),
        status=WorkspaceStatusSchema(phase="idle"),
    )


@pytest.fixture
def populated_workspace_state() -> WorkspaceStateSchema:
    task = TaskSchema(
        task_id="t-1",
        title="Implement login",
        description="Build the login form and submit flow",
        assignee="alice",
        priority="high",
        story_points=3,
        dependencies=["t-0"],
        reasoning_summary="Alice has prior auth experience.",
        confidence_score=0.91,
    )
    sprint = SprintSchema(
        sprint_id="s-1",
        title="Sprint 1",
        goal="Ship authentication foundation",
        start_date="2026-06-03",
        end_date="2026-06-17",
        tasks=[task],
    )
    return WorkspaceStateSchema(
        workspace_id="ws-002",
        metadata=WorkspaceMetadataSchema(
            workspace_id="ws-002",
            workspace_name="Login Feature",
            owner="delivery",
            created_at="2026-06-02T09:00:00Z",
            updated_at="2026-06-02T10:00:00Z",
        ),
        transcript={"source": "meeting", "summary": "Build login"},
        plan=SprintPlanSchema(project_name="Auth Project", sprints=[sprint]),
        assignments=[
            AssignmentSchema(
                task_id="t-1",
                employee_id="alice",
                reasoning="Strong skill match.",
            )
        ],
        evaluation=EvaluationSummarySchema(
            context_relevance=0.8,
            assignment_confidence=0.9,
            retrieval_precision=0.75,
            sprint_balance=0.85,
            workload_distribution=0.7,
        ),
        warnings=[
            WarningSchema(
                warning_id="w-1",
                code="LOW_CONFIDENCE_ASSIGNMENT",
                severity="warning",
                message="Assignment confidence is close to threshold.",
                affected_entities=["t-1"],
            )
        ],
        reasoning=[
            ReasoningEventSchema(
                timestamp="2026-06-02T09:30:00Z",
                event_type="assignment",
                title="Assignment selected",
                summary="Alice was selected for the login task.",
            )
        ],
        operations_history=[
            OperationSchema(
                operation_id="op-1",
                operation_type="CHANGE_PRIORITY",
                payload={"task_id": "t-1", "priority": "high"},
                timestamp="2026-06-02T09:45:00Z",
            )
        ],
        repair_actions=[
            RepairActionSchema(
                repair_id="r-1",
                action_type="rebalance",
                reason="Sprint load exceeded threshold.",
                affected_entities=["s-1"],
            )
        ],
        status=WorkspaceStatusSchema(
            phase="complete",
            last_updated="2026-06-02T10:00:00Z",
        ),
    )


@pytest.fixture
def json_storage(tmp_path: Path) -> JsonWorkspaceStorage:
    return JsonWorkspaceStorage(storage_dir=tmp_path)


@pytest.fixture
def storage_service(json_storage: JsonWorkspaceStorage) -> WorkspaceStorageService:
    return WorkspaceStorageService(repository=json_storage)


@pytest.fixture
def retrieval_service(json_storage: JsonWorkspaceStorage) -> WorkspaceRetrievalService:
    return WorkspaceRetrievalService(repository=json_storage)


@pytest.fixture
def sqlite_repo(tmp_path: Path) -> SqliteWorkspaceRepository:
    return SqliteWorkspaceRepository(db_path=tmp_path / "workspaces.db")


@pytest.fixture
def integration_storage_service(
    sqlite_repo: SqliteWorkspaceRepository,
) -> WorkspaceStorageService:
    return WorkspaceStorageService(repository=sqlite_repo)


@pytest.fixture
def integration_retrieval_service(
    sqlite_repo: SqliteWorkspaceRepository,
) -> WorkspaceRetrievalService:
    return WorkspaceRetrievalService(repository=sqlite_repo)
