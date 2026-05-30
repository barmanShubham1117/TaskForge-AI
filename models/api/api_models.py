from dataclasses import dataclass
from typing import Any
from models.workspace.workspace_state import WorkspaceState


@dataclass
class GeneratePlanRequest:
    transcript: str


@dataclass
class GeneratePlanResponse:
    workspace: WorkspaceState


@dataclass
class GetWorkspaceResponse:
    workspace: WorkspaceState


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
