from __future__ import annotations

from models.workspace.workspace_state_schema import WorkspaceStateSchema
from services.workspace.repository import WorkspaceRepository
from utils.logger import get_logger

logger = get_logger(__name__)


class WorkspaceRetrievalService:
    def __init__(self, repository: WorkspaceRepository) -> None:
        self._repository = repository

    def get_workspace(self, workspace_id: str) -> WorkspaceStateSchema | None:
        logger.info("Loading workspace: %s", workspace_id)
        state = self._repository.load(workspace_id)
        if state is None:
            logger.warning("Workspace not found: %s", workspace_id)
        return state

    def workspace_exists(self, workspace_id: str) -> bool:
        return self._repository.exists(workspace_id)
