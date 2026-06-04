from __future__ import annotations

from models.api.export import TrelloExportRequest
from models.export import (
    ExportBoardPlan,
    ExportCredentialValidationResult,
    ExportCredentials,
    ExportMode,
    ExportOptions,
    ExportProvider,
    ExportProviderCapabilities,
    ExportResult,
    ExportStatus,
    ExportSummary,
    TrelloCredentials,
)
from models.workspace.workspace_state_schema import (
    SprintPlanSchema,
    SprintSchema,
    TaskSchema,
    WorkspaceMetadataSchema,
    WorkspaceStateSchema,
)
from repositories.export import ExportRepositoryRegistry
from services.export.time import utc_now
from services.workspace.repository import WorkspaceRepository
from services.workspace.retrieval_service import WorkspaceRetrievalService
from services.workspace.storage_service import WorkspaceStorageService
from app.orchestration.export_pipeline import ExportPipeline


def test_export_pipeline_uses_registered_repository_and_appends_history() -> None:
    workspace = _workspace()
    workspace_repository = InMemoryWorkspaceRepository(workspace)
    export_repository = FakeExportRepository()
    registry = ExportRepositoryRegistry()
    registry.register(export_repository)
    pipeline = ExportPipeline(
        retrieval_service=WorkspaceRetrievalService(workspace_repository),
        storage_service=WorkspaceStorageService(workspace_repository),
        repository_registry=registry,
    )
    events: list[str] = []

    response = pipeline.export_trello(
        "workspace-1",
        TrelloExportRequest(
            credentials=TrelloCredentials(api_key="key", token="token"),
        ),
        event_sink=lambda event, payload, workspace_id: events.append(event),
    )

    assert response.success is True
    assert export_repository.exported_plan is not None
    assert export_repository.exported_plan.workspace_id == "workspace-1"
    assert len(workspace_repository.state.metadata.exports) == 1
    assert workspace_repository.state.metadata.exports[0]["provider"] == "trello"
    assert "export.completed" in events
    assert workspace_repository.state.plan.sprints[0].tasks[0].title == "Build API"


class FakeExportRepository:
    provider = ExportProvider.TRELLO

    def __init__(self) -> None:
        self.exported_plan: ExportBoardPlan | None = None

    def capabilities(self) -> ExportProviderCapabilities:
        return ExportProviderCapabilities(provider=self.provider)

    def validate_credentials(self, credentials: ExportCredentials) -> ExportCredentialValidationResult:
        return ExportCredentialValidationResult(valid=True, provider=self.provider)

    def export_board(
        self,
        plan: ExportBoardPlan,
        credentials: ExportCredentials,
        options: ExportOptions,
        event_sink=None,
        export_id: str | None = None,
    ) -> ExportResult:
        self.exported_plan = plan
        return ExportResult(
            export_id=export_id or "export-1",
            provider=self.provider,
            status=ExportStatus.COMPLETED,
            summary=ExportSummary(
                sprints_total=1,
                sprints_exported=1,
                tasks_total=1,
                cards_created=1,
                cards_failed=0,
            ),
            started_at=utc_now(),
            completed_at=utc_now(),
        )


class InMemoryWorkspaceRepository(WorkspaceRepository):
    def __init__(self, state: WorkspaceStateSchema) -> None:
        self.state = state

    def save(self, state: WorkspaceStateSchema) -> None:
        self.state = state

    def load(self, workspace_id: str) -> WorkspaceStateSchema | None:
        return self.state if self.state.workspace_id == workspace_id else None

    def update(self, state: WorkspaceStateSchema) -> None:
        self.state = state

    def exists(self, workspace_id: str) -> bool:
        return self.state.workspace_id == workspace_id

    def list(self):
        return []


def _workspace() -> WorkspaceStateSchema:
    return WorkspaceStateSchema(
        workspace_id="workspace-1",
        metadata=WorkspaceMetadataSchema(workspace_id="workspace-1"),
        plan=SprintPlanSchema(
            project_name="Demo Project",
            sprints=[
                SprintSchema(
                    sprint_id="sprint-1",
                    title="Sprint 1",
                    tasks=[
                        TaskSchema(
                            task_id="task-1",
                            title="Build API",
                            description="Build API endpoint.",
                            assignee="Priya",
                            priority="high",
                            story_points=5,
                            reasoning_summary="Good fit.",
                        )
                    ],
                )
            ],
        ),
    )
