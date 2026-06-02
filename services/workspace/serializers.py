from __future__ import annotations

import json

from models.workspace.workspace_state_schema import WorkspaceStateSchema
from services.workspace.repository import WorkspacePersistenceError
from utils.logger import get_logger

logger = get_logger(__name__)


def serialize(state: WorkspaceStateSchema) -> str:
    """Serialize WorkspaceStateSchema to a JSON string for storage."""
    try:
        data = state.model_dump(mode="json")
        return json.dumps(data, indent=2)
    except Exception as error:
        logger.error(
            "Failed to serialize workspace %s: %s",
            state.workspace_id,
            error,
            exc_info=True,
        )
        raise WorkspacePersistenceError(
            f"Failed to serialize workspace {state.workspace_id}: {error}"
        ) from error


def deserialize(state_json: str, workspace_id: str) -> WorkspaceStateSchema:
    """Deserialize a JSON string row back to WorkspaceStateSchema."""
    try:
        data = json.loads(state_json)
        return WorkspaceStateSchema.model_validate(data)
    except Exception as error:
        logger.error(
            "Failed to deserialize workspace %s: %s",
            workspace_id,
            error,
            exc_info=True,
        )
        raise WorkspacePersistenceError(
            f"Failed to deserialize workspace {workspace_id}: {error}"
        ) from error
