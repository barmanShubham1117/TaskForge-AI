from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from models.workspace.workspace_state_schema import (
    WorkspaceStateSchema,
    WorkspaceSummarySchema,
)
from services.workspace.repository import WorkspacePersistenceError, WorkspaceRepository
from services.workspace.summaries import build_workspace_summary
from utils.logger import get_logger

logger = get_logger(__name__)

WORKSPACE_DATA_DIR = Path("workspace_data")


class JsonWorkspaceStorage(WorkspaceRepository):
    def __init__(self, storage_dir: Path = WORKSPACE_DATA_DIR) -> None:
        self._dir = storage_dir
        try:
            self._dir.mkdir(parents=True, exist_ok=True)
            self._dir = self._dir.resolve()
        except Exception as error:
            logger.error(
                "Failed to initialize workspace storage directory %s: %s",
                self._dir,
                error,
                exc_info=True,
            )
            raise WorkspacePersistenceError(
                f"Failed to initialize workspace storage directory: {error}"
            ) from error

    def _path(self, workspace_id: str) -> Path:
        path = (self._dir / f"{workspace_id}.json").resolve()
        if path.parent != self._dir:
            raise WorkspacePersistenceError(f"Invalid workspace ID: {workspace_id}")
        return path

    def save(self, state: WorkspaceStateSchema) -> None:
        path = self._path(state.workspace_id)
        if path.exists():
            raise WorkspacePersistenceError(
                f"Workspace already exists: {state.workspace_id}"
            )

        self._write_state(path=path, state=state, action="persist")

    def load(self, workspace_id: str) -> WorkspaceStateSchema | None:
        path = self._path(workspace_id)
        if not path.exists():
            return None

        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return WorkspaceStateSchema.model_validate(data)
        except Exception as error:
            logger.error(
                "Failed to load workspace %s: %s", workspace_id, error, exc_info=True
            )
            raise WorkspacePersistenceError(
                f"Failed to load workspace {workspace_id}: {error}"
            ) from error

    def update(self, state: WorkspaceStateSchema) -> None:
        path = self._path(state.workspace_id)
        if not path.exists():
            raise WorkspacePersistenceError(f"Workspace not found: {state.workspace_id}")

        self._write_state(path=path, state=state, action="update")

    def exists(self, workspace_id: str) -> bool:
        try:
            return self._path(workspace_id).exists()
        except Exception as error:
            logger.error(
                "Failed to check workspace %s existence: %s",
                workspace_id,
                error,
                exc_info=True,
            )
            raise WorkspacePersistenceError(
                f"Failed to check workspace {workspace_id} existence: {error}"
            ) from error

    def list(self) -> list[WorkspaceSummarySchema]:
        try:
            paths = sorted(
                self._dir.glob("*.json"),
                key=lambda path: path.stat().st_mtime,
                reverse=True,
            )
            summaries = []
            for path in paths:
                workspace_id = path.stem
                state = self.load(workspace_id)
                if state is None:
                    continue
                modified_at = _timestamp_from_file(path)
                summaries.append(
                    build_workspace_summary(
                        state,
                        created_at=modified_at,
                        updated_at=modified_at,
                    )
                )
            return summaries
        except WorkspacePersistenceError:
            raise
        except Exception as error:
            logger.error(
                "Failed to list workspace summaries: %s",
                error,
                exc_info=True,
            )
            raise WorkspacePersistenceError(
                f"Failed to list workspace summaries: {error}"
            ) from error

    def _write_state(
        self, path: Path, state: WorkspaceStateSchema, action: str
    ) -> None:
        try:
            data = _model_dump_json_safe(state)
            path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        except Exception as error:
            logger.error(
                "Failed to %s workspace %s: %s",
                action,
                state.workspace_id,
                error,
                exc_info=True,
            )
            raise WorkspacePersistenceError(
                f"Failed to {action} workspace {state.workspace_id}: {error}"
            ) from error


def _model_dump_json_safe(state: WorkspaceStateSchema) -> dict[str, Any]:
    return state.model_dump(mode="json")


def _timestamp_from_file(path: Path) -> str:
    from datetime import datetime, timezone

    return datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat().replace(
        "+00:00",
        "Z",
    )
