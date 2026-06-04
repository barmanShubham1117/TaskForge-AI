from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, field_validator

from models.workspace.workspace_state import WorkspaceState
from models.workspace.workspace_state_schema import WorkspaceStateSchema
from models.workspace.workspace_state_schema import WorkspaceSummarySchema


class GeneratePlanRequest(BaseModel):
    transcript: str

    @field_validator("transcript")
    @classmethod
    def transcript_must_not_be_empty(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("transcript must not be empty")
        return value.strip()


class GeneratePlanResponse(BaseModel):
    workspace: WorkspaceStateSchema


class GetWorkspaceResponse(BaseModel):
    workspace: WorkspaceStateSchema


class ListWorkspacesResponse(BaseModel):
    workspaces: list[WorkspaceSummarySchema]
    total: int


class ClarificationQuestionResponse(BaseModel):
    field: str
    question: str


class ClarificationResponse(BaseModel):
    missing_fields: list[str]
    questions: list[ClarificationQuestionResponse]
    has_gaps: bool


@dataclass
class PostOperationsRequest:
    workspace_id: str
    operation: Any


@dataclass
class PostOperationsResponse:
    workspace: WorkspaceState


@dataclass
class PostExportTrelloRequest:
    workspace_id: str
    api_key: str
    token: str


@dataclass
class PostExportTrelloResponse:
    export_id: str
