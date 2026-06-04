from __future__ import annotations

from unittest.mock import patch

import pytest

fastapi = pytest.importorskip("fastapi")
testclient = pytest.importorskip("fastapi.testclient")

FastAPI = fastapi.FastAPI
TestClient = testclient.TestClient

from app.api.clarification import router
from models.workspace.clarification import ClarificationArtifact, ClarificationQuestion


def test_clarification_route_returns_questions():
    client = _client()
    artifact = ClarificationArtifact(
        missing_fields=["timeline"],
        questions=[
            ClarificationQuestion(
                field="timeline",
                question="What is the expected delivery timeline?",
            ),
        ],
        has_gaps=True,
    )

    with patch("app.api.clarification.run_clarification", return_value=artifact):
        response = client.post("/api/clarification", json={"transcript": "Build the workspace."})

    assert response.status_code == 200
    assert response.json() == {
        "missing_fields": ["timeline"],
        "questions": [
            {
                "field": "timeline",
                "question": "What is the expected delivery timeline?",
            },
        ],
        "has_gaps": True,
    }


def test_clarification_route_rejects_empty_transcript():
    response = _client().post("/api/clarification", json={"transcript": " "})

    assert response.status_code == 422


def _client() -> TestClient:
    app = FastAPI()
    app.include_router(router, prefix="/api")
    return TestClient(app)
