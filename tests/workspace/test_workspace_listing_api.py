import asyncio
import json

import pytest

fastapi_responses = pytest.importorskip("fastapi.responses")

JSONResponse = fastapi_responses.JSONResponse

import app.api.plan as plan_api
from models.workspace.workspace_state_schema import WorkspaceSummarySchema
from services.workspace.repository import WorkspacePersistenceError


class FakeRepository:
    pass


class FakeRetrievalService:
    def __init__(self, repository):
        self.repository = repository

    def list_workspaces(self):
        return [
            WorkspaceSummarySchema(
                workspace_id="ws-002",
                workspace_name="Login Feature",
                project_name="Auth Project",
                created_at="2026-06-02T09:00:00Z",
                updated_at="2026-06-02T10:00:00Z",
                status_phase="complete",
                sprint_count=1,
                task_count=3,
                warning_count=1,
            )
        ]


class FailingRetrievalService:
    def __init__(self, repository):
        self.repository = repository

    def list_workspaces(self):
        raise WorkspacePersistenceError("database unavailable")


def test_list_workspaces_route_returns_summaries(monkeypatch):
    monkeypatch.setattr(plan_api, "SqliteWorkspaceRepository", FakeRepository)
    monkeypatch.setattr(plan_api, "WorkspaceRetrievalService", FakeRetrievalService)

    response = asyncio.run(plan_api.list_workspaces())

    assert response.total == 1
    assert response.workspaces[0].workspace_id == "ws-002"
    assert response.workspaces[0].task_count == 3


def test_list_workspaces_route_maps_persistence_failure(monkeypatch):
    monkeypatch.setattr(plan_api, "SqliteWorkspaceRepository", FakeRepository)
    monkeypatch.setattr(plan_api, "WorkspaceRetrievalService", FailingRetrievalService)

    response = asyncio.run(plan_api.list_workspaces())

    assert isinstance(response, JSONResponse)
    assert response.status_code == 500
    assert json.loads(response.body) == {
        "error": "WorkspaceListFailed",
        "message": "Workspace summaries could not be loaded.",
        "code": "WORKSPACE_LIST_FAILED",
    }
