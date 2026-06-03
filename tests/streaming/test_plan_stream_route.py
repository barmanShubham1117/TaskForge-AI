from __future__ import annotations

import json
from unittest.mock import patch

import pytest

fastapi = pytest.importorskip("fastapi")
testclient = pytest.importorskip("fastapi.testclient")

FastAPI = fastapi.FastAPI
TestClient = testclient.TestClient

from app.api.plan_stream import router
from app.orchestration.planner_pipeline import PipelineStageError
from models.workspace.workspace_state_schema import (
    SprintPlanSchema,
    WorkspaceMetadataSchema,
    WorkspaceStateSchema,
)


def test_stream_route_returns_text_event_stream():
    response = _post_stream(SuccessfulOrchestrator())

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")


def test_successful_stream_includes_workflow_started():
    response = _post_stream(SuccessfulOrchestrator())

    events = _parse_events(response.text)

    assert events[0]["event"] == "workflow.started"


def test_successful_stream_includes_workspace_updated_with_final_workspace():
    response = _post_stream(SuccessfulOrchestrator())

    events = _parse_events(response.text)
    workspace_event = next(event for event in events if event["event"] == "workspace.updated")

    assert workspace_event["payload"]["workspace"]["workspace_id"] == "workspace-1"


def test_successful_stream_ends_with_workflow_completed():
    response = _post_stream(SuccessfulOrchestrator())

    events = _parse_events(response.text)

    assert events[-1]["event"] == "workflow.completed"


def test_checkpoint_failure_stream_includes_workflow_failed():
    response = _post_stream(FailingOrchestrator())

    events = _parse_events(response.text)

    assert [event["event"] for event in events] == [
        "workflow.started",
        "checkpoint.failed",
        "workflow.failed",
    ]


def _post_stream(orchestrator):
    client = _client()
    with patch("app.api.plan_stream._build_orchestrator", return_value=orchestrator):
        return client.post(
            "/api/generate-plan/stream",
            json={"transcript": "Build a planning workspace."},
        )


def _client() -> TestClient:
    app = FastAPI()
    app.include_router(router, prefix="/api")
    return TestClient(app)


def _parse_events(body: str) -> list[dict]:
    events = []
    for frame in body.strip().split("\n\n"):
        lines = frame.splitlines()
        data_line = next(line for line in lines if line.startswith("data: "))
        events.append(json.loads(_strip_data_prefix(data_line)))
    return events


def _strip_data_prefix(line: str) -> str:
    prefix = "data: "
    assert line.startswith(prefix)
    return line[len(prefix):]


class SuccessfulOrchestrator:
    def run(self, transcript: str, event_sink):
        workspace = _workspace()
        workspace_id = workspace.workspace_id
        event_sink(
            "workflow.started",
            {"workspace_id": workspace_id, "transcript_received": True},
            workspace_id,
        )
        event_sink(
            "workspace.updated",
            {"workspace": workspace.model_dump(mode="json")},
            workspace_id,
        )
        event_sink(
            "workflow.completed",
            {"workspace_id": workspace_id, "progress": 1.0},
            workspace_id,
        )
        return workspace


class FailingOrchestrator:
    def run(self, transcript: str, event_sink):
        workspace_id = "workspace-1"
        error = PipelineStageError(
            stage="planner",
            code="PLANNER_OUTPUT_EMPTY",
            detail="Planner output must include at least one task and one sprint.",
        )
        event_sink(
            "workflow.started",
            {"workspace_id": workspace_id, "transcript_received": True},
            workspace_id,
        )
        event_sink(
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
        event_sink(
            "workflow.failed",
            {
                "workspace_id": workspace_id,
                "stage": error.stage,
                "code": error.code,
                "message": error.detail,
            },
            workspace_id,
        )
        raise error


def _workspace() -> WorkspaceStateSchema:
    return WorkspaceStateSchema(
        workspace_id="workspace-1",
        metadata=WorkspaceMetadataSchema(workspace_id="workspace-1"),
        plan=SprintPlanSchema(project_name="TaskForge Plan"),
    )
