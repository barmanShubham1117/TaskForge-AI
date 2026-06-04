from __future__ import annotations

import sqlite3
from pathlib import Path

from services.workspace.repository import WorkspacePersistenceError
from utils.logger import get_logger

logger = get_logger(__name__)


CREATE_WORKSPACES_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS workspaces (
    workspace_id  TEXT PRIMARY KEY,
    state_json    TEXT NOT NULL,
    created_at    TEXT NOT NULL,
    updated_at    TEXT NOT NULL
);
"""


def initialize_database(db_path: Path) -> None:
    """Create the workspaces table if it does not already exist."""
    try:
        logger.info("Initializing SQLite workspace database: %s", db_path)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(db_path) as connection:
            connection.execute(CREATE_WORKSPACES_TABLE_SQL)
        logger.info("SQLite workspace database ready: %s", db_path)
    except Exception as error:
        logger.error(
            "Failed to initialize SQLite workspace database %s: %s",
            db_path,
            error,
            exc_info=True,
        )
        raise WorkspacePersistenceError(
            f"Failed to initialize SQLite workspace database: {error}"
        ) from error
