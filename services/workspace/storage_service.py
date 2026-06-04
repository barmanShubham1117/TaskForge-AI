from __future__ import annotations

from models.workspace.workspace_state_schema import WorkspaceStateSchema
from services.workspace.repository import WorkspaceRepository
from utils.logger import get_logger

logger = get_logger(__name__)


class WorkspaceStorageService:
    def __init__(self, repository: WorkspaceRepository) -> None:
        self._repository = repository

    def save_workspace(self, state: WorkspaceStateSchema) -> None:
        logger.info("Saving workspace: %s", state.workspace_id)
        self._repository.save(state)
        logger.info("Workspace saved: %s", state.workspace_id)

    def update_workspace(self, state: WorkspaceStateSchema) -> None:
        logger.info("Updating workspace: %s", state.workspace_id)
        self._repository.update(state)
        logger.info("Workspace updated: %s", state.workspace_id)
