from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from models.workspace.workspace_state_schema import WorkspaceStateSchema
from models.workspace.workspace_state_schema import WorkspaceSummarySchema
from services.workspace.db_init import initialize_database
from services.workspace.repository import WorkspacePersistenceError, WorkspaceRepository
from services.workspace.serializers import deserialize, serialize
from services.workspace.summaries import build_workspace_summary
from utils.logger import get_logger

logger = get_logger(__name__)

WORKSPACE_DB_PATH = Path("workspace_data") / "workspaces.db"


class SqliteWorkspaceRepository(WorkspaceRepository):
    def __init__(self, db_path: Path = WORKSPACE_DB_PATH) -> None:
        self._db_path = db_path
        initialize_database(self._db_path)

    def save(self, state: WorkspaceStateSchema) -> None:
        workspace_id = state.workspace_id
        if self.exists(workspace_id):
            raise WorkspacePersistenceError(f"Workspace already exists: {workspace_id}")

        timestamp = _utc_timestamp()
        state_json = serialize(state)
        try:
            logger.info("Saving workspace: %s", workspace_id)
            with self._connect() as connection:
                connection.execute(
                    """
                    INSERT INTO workspaces (
                        workspace_id,
                        state_json,
                        created_at,
                        updated_at
                    )
                    VALUES (?, ?, ?, ?)
                    """,
                    (workspace_id, state_json, timestamp, timestamp),
                )
            logger.info("Workspace saved: %s", workspace_id)
        except sqlite3.Error as error:
            logger.error(
                "Failed to persist workspace %s: %s",
                workspace_id,
                error,
                exc_info=True,
            )
            raise WorkspacePersistenceError(
                f"Failed to persist workspace {workspace_id}: {error}"
            ) from error

    def load(self, workspace_id: str) -> WorkspaceStateSchema | None:
        try:
            logger.info("Loading workspace: %s", workspace_id)
            with self._connect() as connection:
                row = connection.execute(
                    "SELECT state_json FROM workspaces WHERE workspace_id = ?",
                    (workspace_id,),
                ).fetchone()
        except sqlite3.Error as error:
            logger.error(
                "Failed to load workspace %s: %s",
                workspace_id,
                error,
                exc_info=True,
            )
            raise WorkspacePersistenceError(
                f"Failed to load workspace {workspace_id}: {error}"
            ) from error

        if row is None:
            return None
        return deserialize(row[0], workspace_id)

    def update(self, state: WorkspaceStateSchema) -> None:
        workspace_id = state.workspace_id
        if not self.exists(workspace_id):
            raise WorkspacePersistenceError(f"Workspace not found: {workspace_id}")

        timestamp = _utc_timestamp()
        state_json = serialize(state)
        try:
            logger.info("Updating workspace: %s", workspace_id)
            with self._connect() as connection:
                connection.execute(
                    """
                    UPDATE workspaces
                    SET state_json = ?, updated_at = ?
                    WHERE workspace_id = ?
                    """,
                    (state_json, timestamp, workspace_id),
                )
            logger.info("Workspace updated: %s", workspace_id)
        except sqlite3.Error as error:
            logger.error(
                "Failed to update workspace %s: %s",
                workspace_id,
                error,
                exc_info=True,
            )
            raise WorkspacePersistenceError(
                f"Failed to update workspace {workspace_id}: {error}"
            ) from error

    def exists(self, workspace_id: str) -> bool:
        try:
            with self._connect() as connection:
                row = connection.execute(
                    "SELECT 1 FROM workspaces WHERE workspace_id = ?",
                    (workspace_id,),
                ).fetchone()
            return row is not None
        except sqlite3.Error as error:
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
            logger.info("Listing workspace summaries.")
            with self._connect() as connection:
                rows = connection.execute(
                    """
                    SELECT workspace_id, state_json, created_at, updated_at
                    FROM workspaces
                    ORDER BY updated_at DESC, workspace_id DESC
                    """
                ).fetchall()
        except sqlite3.Error as error:
            logger.error(
                "Failed to list workspace summaries: %s",
                error,
                exc_info=True,
            )
            raise WorkspacePersistenceError(
                f"Failed to list workspace summaries: {error}"
            ) from error

        summaries = []
        for workspace_id, state_json, created_at, updated_at in rows:
            state = deserialize(state_json, workspace_id)
            summaries.append(
                build_workspace_summary(
                    state,
                    created_at=created_at,
                    updated_at=updated_at,
                )
            )
        return summaries

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self._db_path, isolation_level=None)


def _utc_timestamp() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
