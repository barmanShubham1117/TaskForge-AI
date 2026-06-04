# Feature Specification
# TaskForge AI — Phase 2
# Task 12: Workspace Persistence Infrastructure (SQLite)

Version: 1.0
Priority: High
Dependencies: Task 10 (Workspace Persistence — JSON), Task 11 (Planner Pipeline Orchestrator)
Owner: AI Agent

---

# Implementation Boundary

This task replaces `JsonWorkspaceStorage` as the active `WorkspaceRepository` implementation with a SQLite-backed implementation while leaving the repository interface, service facades, and all calling code completely unchanged.

The scope is limited to:
- Introducing a SQLite database as the persistence backend for `WorkspaceState` records
- Implementing `SqliteWorkspaceRepository` as a concrete `WorkspaceRepository`
- Adding database initialization and schema migration utilities
- Adding serialization/deserialization utilities for `WorkspaceStateSchema` ↔ SQLite rows
- Wiring `SqliteWorkspaceRepository` into the existing service layer
- Writing unit and integration tests for the new repository

This is a backend-only storage infrastructure change. No API endpoints change. No orchestration logic changes. No planning logic changes. No frontend changes.

Do not implement workspace listing, search, pagination, multi-user isolation, or encryption in this task.

---

# Objective

Replace the file-per-workspace JSON storage implementation with a structured SQLite backend while keeping the `WorkspaceRepository` interface, `WorkspaceStorageService`, `WorkspaceRetrievalService`, and all orchestration code completely unchanged.

The storage implementation must remain swappable. Replacing `SqliteWorkspaceRepository` with any other `WorkspaceRepository` implementation must require zero changes outside `services/workspace/`.

---

# Success Criteria

- `WorkspaceState` is saved to a SQLite database and reloaded with structural fidelity
- `WorkspaceRepository` interface requires zero changes
- `WorkspaceStorageService` and `WorkspaceRetrievalService` require zero changes
- `SqliteWorkspaceRepository` satisfies all four `WorkspaceRepository` contract operations
- The database schema is initialized automatically on first use
- A round-trip (save → load) produces an identical `WorkspaceStateSchema`
- `WorkspacePersistenceError` is raised on duplicate save, update-on-missing, and I/O failures
- All existing workspace and orchestration test suites continue to pass
- Unit tests for `SqliteWorkspaceRepository` cover all contract operations and error paths
- Proper logging using `utils/logger.py`

---

# Scope

## Included

- `services/workspace/sqlite_repository.py` — `SqliteWorkspaceRepository` concrete implementation
- `services/workspace/db_init.py` — database initialization and schema setup
- `services/workspace/serializers.py` — serialization/deserialization between `WorkspaceStateSchema` and SQLite row format
- Updated `services/workspace/__init__.py` — exports `SqliteWorkspaceRepository`
- `tests/workspace/test_sqlite_repository.py` — unit tests for the new repository

## Excluded

- Changes to `WorkspaceRepository`, `WorkspaceStorageService`, or `WorkspaceRetrievalService`
- Changes to `WorkspaceStateSchema` or any model under `models/`
- API endpoint changes
- Orchestration changes
- Workspace listing, search, pagination, or deletion endpoints
- Authentication or access control
- Alembic or migration versioning infrastructure
- Frontend changes
- Repair, evaluation, or validation logic

---

# Architecture Rules

## Rule 1 — Repository Pattern Preserved

`SqliteWorkspaceRepository` implements `WorkspaceRepository` and nothing else. The interface contract is unchanged.

## Rule 2 — Replaceable Storage

Switching back to `JsonWorkspaceStorage` or forward to a different backend must require only changing the concrete class injected into `WorkspaceStorageService` and `WorkspaceRetrievalService`. No other code changes.

## Rule 3 — No Business Logic in Persistence

`SqliteWorkspaceRepository`, `db_init.py`, and `serializers.py` must not contain planning logic, evaluation logic, validation logic, or assignment logic. They persist, initialize, and serialize only.

## Rule 4 — Independence from Planning Workflow

The persistence layer must not import from `agents/`, `app/`, or any orchestration module. It depends only on `models/workspace/workspace_state_schema.py`, `services/workspace/repository.py`, `utils/logger.py`, and the Python standard library (`sqlite3`, `json`, `pathlib`).

## Rule 5 — Serialization Isolated in One Module

All logic for converting `WorkspaceStateSchema` to a storable row and back belongs exclusively in `services/workspace/serializers.py`. The repository class must not contain inline serialization logic.

## Rule 6 — Schema Initialized on Construction

`SqliteWorkspaceRepository.__init__` calls `db_init.initialize_database(db_path)` which creates the database file and the `workspaces` table if either does not already exist. Application code must never need to run a separate setup step.

---

# Database Schema Design

## Database Location

```
workspace_data/
└── workspaces.db
```

The default path is `workspace_data/workspaces.db`. This is configurable via the `SqliteWorkspaceRepository` constructor to support test isolation.

`workspace_data/` is already gitignored.

## Table: `workspaces`

```sql
CREATE TABLE IF NOT EXISTS workspaces (
    workspace_id  TEXT PRIMARY KEY,
    state_json    TEXT NOT NULL,
    created_at    TEXT NOT NULL,
    updated_at    TEXT NOT NULL
);
```

| Column | Type | Purpose |
|---|---|---|
| `workspace_id` | `TEXT PRIMARY KEY` | Unique workspace identifier |
| `state_json` | `TEXT NOT NULL` | Full `WorkspaceStateSchema` serialized as JSON |
| `created_at` | `TEXT NOT NULL` | ISO 8601 UTC timestamp set on insert |
| `updated_at` | `TEXT NOT NULL` | ISO 8601 UTC timestamp updated on upsert |

### Design Decisions

- `state_json` stores the complete serialized workspace as a single column. This keeps the schema minimal, avoids schema coupling to `WorkspaceStateSchema` field changes, and supports the full round-trip without relational decomposition.
- `created_at` and `updated_at` are infrastructure timestamps managed by the repository, not by application logic.
- No foreign keys, indexes, or additional tables are introduced in this task.

---

# Repository Interface (Unchanged)

The `WorkspaceRepository` and `WorkspacePersistenceError` in `services/workspace/repository.py` are not modified.

```python
class WorkspaceRepository(ABC):
    @abstractmethod
    def save(self, state: WorkspaceStateSchema) -> None: ...

    @abstractmethod
    def load(self, workspace_id: str) -> WorkspaceStateSchema | None: ...

    @abstractmethod
    def update(self, state: WorkspaceStateSchema) -> None: ...

    @abstractmethod
    def exists(self, workspace_id: str) -> bool: ...
```

### Contract Rules (Unchanged)

- `save` inserts a new row. Raises `WorkspacePersistenceError` if the workspace already exists.
- `load` returns `WorkspaceStateSchema` for the given ID, or `None` if not found.
- `update` overwrites the `state_json` and `updated_at` for an existing row. Raises `WorkspacePersistenceError` if the workspace does not exist.
- `exists` returns `True` if a row exists for the given `workspace_id`.

---

# Module Design

## `services/workspace/db_init.py`

Responsible for creating the database file and running the table creation DDL.

```python
def initialize_database(db_path: Path) -> None:
    """Create the workspaces table if it does not already exist."""
```

- Creates all parent directories of `db_path` if missing.
- Executes `CREATE TABLE IF NOT EXISTS workspaces (...)`.
- Does not insert, query, or modify rows.
- Raises `WorkspacePersistenceError` on failure.
- Called only by `SqliteWorkspaceRepository.__init__`.

---

## `services/workspace/serializers.py`

Responsible for converting between `WorkspaceStateSchema` and the row format used by SQLite.

```python
def serialize(state: WorkspaceStateSchema) -> str:
    """Serialize WorkspaceStateSchema to a JSON string for storage."""

def deserialize(state_json: str, workspace_id: str) -> WorkspaceStateSchema:
    """Deserialize a JSON string row back to WorkspaceStateSchema."""
```

- `serialize` calls `state.model_dump(mode="json")` and returns `json.dumps(data, indent=2)`.
- `deserialize` calls `json.loads(state_json)` and returns `WorkspaceStateSchema.model_validate(data)`.
- Both raise `WorkspacePersistenceError` on failure, wrapping the original exception.
- No I/O. No database access. Pure transformation.

---

## `services/workspace/sqlite_repository.py`

Concrete `WorkspaceRepository` implementation backed by SQLite.

```python
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from models.workspace.workspace_state_schema import WorkspaceStateSchema
from services.workspace.db_init import initialize_database
from services.workspace.repository import WorkspacePersistenceError, WorkspaceRepository
from services.workspace.serializers import deserialize, serialize
from utils.logger import get_logger

logger = get_logger(__name__)

WORKSPACE_DB_PATH = Path("workspace_data") / "workspaces.db"


class SqliteWorkspaceRepository(WorkspaceRepository):

    def __init__(self, db_path: Path = WORKSPACE_DB_PATH) -> None:
        self._db_path = db_path
        initialize_database(self._db_path)

    def save(self, state: WorkspaceStateSchema) -> None: ...

    def load(self, workspace_id: str) -> WorkspaceStateSchema | None: ...

    def update(self, state: WorkspaceStateSchema) -> None: ...

    def exists(self, workspace_id: str) -> bool: ...

    def _connect(self) -> sqlite3.Connection: ...
```

### Implementation Notes

- `_connect` opens a `sqlite3.connect(self._db_path)` connection with `isolation_level=None` (autocommit) and returns it. Each public method opens and closes its own connection within a `with` block.
- `save` checks `exists` first. Raises `WorkspacePersistenceError` if the workspace already exists. Inserts a new row with `created_at` and `updated_at` set to the current UTC timestamp.
- `load` queries by `workspace_id`. Returns `None` if no row found. Calls `deserialize` and wraps failures in `WorkspacePersistenceError`.
- `update` checks `exists` first. Raises `WorkspacePersistenceError` if the workspace does not exist. Updates `state_json` and `updated_at`.
- `exists` queries `SELECT 1 FROM workspaces WHERE workspace_id = ?` and returns whether a row was found.
- All database operations are wrapped in `try/except`. SQLite and serialization failures raise `WorkspacePersistenceError` with the original cause chained.
- Do not log workspace content. Log workspace IDs and operation outcomes only.

---

# Service Layer (Unchanged)

`WorkspaceStorageService` and `WorkspaceRetrievalService` are not modified.

To use the SQLite backend instead of JSON, the caller passes `SqliteWorkspaceRepository` instead of `JsonWorkspaceStorage` at construction time:

```python
# Before (JSON)
repository = JsonWorkspaceStorage()
storage_service = WorkspaceStorageService(repository=repository)

# After (SQLite)
repository = SqliteWorkspaceRepository()
storage_service = WorkspaceStorageService(repository=repository)
```

No other code changes.

---

# Folder Structure

```
services/
└── workspace/
    ├── __init__.py                   # updated — exports SqliteWorkspaceRepository
    ├── repository.py                 # existing — unchanged
    ├── json_storage.py               # existing — unchanged, retained as fallback
    ├── db_init.py                    # NEW — SQLite schema initialization
    ├── serializers.py                # NEW — WorkspaceStateSchema ↔ JSON row conversion
    ├── sqlite_repository.py          # NEW — SqliteWorkspaceRepository
    ├── storage_service.py            # existing — unchanged
    └── retrieval_service.py          # existing — unchanged

tests/
└── workspace/
    ├── __init__.py                   # existing — unchanged
    ├── conftest.py                   # existing — unchanged
    ├── test_json_storage.py          # existing — unchanged
    ├── test_storage_service.py       # existing — unchanged
    ├── test_retrieval_service.py     # existing — unchanged
    └── test_sqlite_repository.py     # NEW

workspace_data/                       # existing gitignored directory
└── workspaces.db                     # created automatically on first use
```

---

# Testing Strategy

All tests use `tmp_path` (pytest fixture) for database isolation. No shared database state between tests. No real filesystem paths.

## `tests/workspace/test_sqlite_repository.py`

### Repository Contract Tests

These tests mirror the existing `test_json_storage.py` contract coverage, applied to the SQLite implementation.

```python
def test_save_creates_row_in_database(tmp_path, minimal_workspace_state)
def test_save_duplicate_raises_persistence_error(tmp_path, minimal_workspace_state)
def test_load_returns_workspace_state(tmp_path, minimal_workspace_state)
def test_load_missing_workspace_returns_none(tmp_path)
def test_update_overwrites_existing_workspace(tmp_path, minimal_workspace_state)
def test_update_missing_workspace_raises_persistence_error(tmp_path, minimal_workspace_state)
def test_exists_returns_true_for_saved_workspace(tmp_path, minimal_workspace_state)
def test_exists_returns_false_for_missing_workspace(tmp_path)
def test_round_trip_preserves_workspace_id(tmp_path, populated_workspace_state)
def test_round_trip_preserves_sprint_structure(tmp_path, populated_workspace_state)
def test_round_trip_preserves_task_fields(tmp_path, populated_workspace_state)
def test_round_trip_preserves_complete_workspace_object(tmp_path, populated_workspace_state)
```

### Initialization Tests

```python
def test_database_file_created_on_init(tmp_path)
def test_workspaces_table_created_on_init(tmp_path)
def test_init_is_idempotent_on_second_construction(tmp_path, minimal_workspace_state)
```

`test_init_is_idempotent_on_second_construction` saves a workspace, constructs a second `SqliteWorkspaceRepository` against the same path, and verifies the saved workspace is still loadable. This confirms `CREATE TABLE IF NOT EXISTS` does not destroy data.

### Serializer Unit Tests

```python
def test_serialize_produces_valid_json_string(minimal_workspace_state)
def test_deserialize_restores_workspace_state(minimal_workspace_state)
def test_serialize_deserialize_round_trip(populated_workspace_state)
def test_deserialize_invalid_json_raises_persistence_error()
def test_deserialize_schema_mismatch_raises_persistence_error()
```

Serializer tests are pure unit tests — no database, no `tmp_path`.

### Service Compatibility Tests

These tests verify the unchanged service facades work with the new repository without modification.

```python
def test_storage_service_save_with_sqlite_repository(tmp_path, minimal_workspace_state)
def test_retrieval_service_get_workspace_with_sqlite_repository(tmp_path, minimal_workspace_state)
def test_storage_service_update_with_sqlite_repository(tmp_path, minimal_workspace_state)
```

Each test constructs `SqliteWorkspaceRepository(db_path=tmp_path / "workspaces.db")`, injects it into the service facade, and exercises the service's public methods.

---

# Error Handling

`WorkspacePersistenceError` (defined in `services/workspace/repository.py`) is raised by `SqliteWorkspaceRepository`, `db_init.py`, and `serializers.py` for all failure cases:

| Condition | Raised By |
|---|---|
| Database file or table cannot be created | `db_init.initialize_database` |
| Workspace already exists on `save` | `SqliteWorkspaceRepository.save` |
| Workspace not found on `update` | `SqliteWorkspaceRepository.update` |
| SQLite query failure | `SqliteWorkspaceRepository` (any method) |
| JSON serialization failure | `serializers.serialize` |
| JSON deserialization failure | `serializers.deserialize` |
| Pydantic validation failure on load | `serializers.deserialize` |

`WorkspaceStorageService` and `WorkspaceRetrievalService` do not catch `WorkspacePersistenceError`. It propagates to the orchestration caller, consistent with the existing error contract.

---

# Logging Standards

Use `utils/logger.py` throughout. Follow the existing logging patterns in `json_storage.py` and the service facades.

```python
logger.info("Initializing SQLite workspace database: %s", db_path)
logger.info("SQLite workspace database ready: %s", db_path)
logger.info("Saving workspace: %s", workspace_id)
logger.info("Workspace saved: %s", workspace_id)
logger.info("Loading workspace: %s", workspace_id)
logger.info("Updating workspace: %s", workspace_id)
logger.info("Workspace updated: %s", workspace_id)
logger.warning("Workspace not found: %s", workspace_id)
logger.error("Failed to persist workspace %s: %s", workspace_id, error)
```

Do not log `state_json` content, workspace plan details, or transcript data.

---

# Integration with Existing Architecture

## Wiring Change

The only integration change is in the construction site where `WorkspaceStorageService` and `WorkspaceRetrievalService` receive their repository. In `app/orchestration/planner_pipeline.py` (or wherever the repository is constructed), replace:

```python
JsonWorkspaceStorage()
```

with:

```python
SqliteWorkspaceRepository()
```

No other files change.

## Existing JSON Storage

`json_storage.py` and `JsonWorkspaceStorage` are retained unchanged. They remain available as a fallback and continue to be covered by their existing tests.

## Existing Test Suites

All existing test suites — `tests/workspace/`, `tests/orchestration/`, `tests/evaluation/`, `tests/validation/`, `tests/assigner/`, `tests/retrieval/`, `tests/planner/`, `tests/clarification/` — must continue to pass without modification.

---

# Implementation Checklist

- [ ] Create `services/workspace/db_init.py` with `initialize_database(db_path)`
- [ ] Create `services/workspace/serializers.py` with `serialize` and `deserialize`
- [ ] Create `services/workspace/sqlite_repository.py` with `SqliteWorkspaceRepository`
- [ ] Update `services/workspace/__init__.py` to export `SqliteWorkspaceRepository`
- [ ] Write `tests/workspace/test_sqlite_repository.py` with all test cases above
- [ ] Update wiring in `app/orchestration/planner_pipeline.py` to use `SqliteWorkspaceRepository`
- [ ] Confirm `workspace_data/` remains gitignored
- [ ] Confirm zero imports from `agents/`, `app/`, or orchestration modules in the persistence layer
- [ ] Confirm all existing test suites pass without modification
- [ ] Confirm `SqliteWorkspaceRepository` satisfies all `WorkspaceRepository` contract rules

---

# Future Extensions (Out of Scope)

- Workspace listing, filtering, and pagination queries
- Workspace soft-delete and archival
- Schema versioning and migration tooling (Alembic)
- Workspace search by metadata fields
- Indexes on `created_at`, `updated_at`, or metadata columns
- Multi-user workspace isolation
- Encryption of `state_json` at rest
- PostgreSQL-backed `WorkspaceRepository` implementation

---

# Acceptance Criteria

1. `WorkspaceStateSchema` serializes to a JSON string and deserializes back with structural fidelity
2. `SqliteWorkspaceRepository` satisfies all four `WorkspaceRepository` contract operations
3. `save` raises `WorkspacePersistenceError` on duplicate `workspace_id`
4. `update` raises `WorkspacePersistenceError` when the workspace does not exist
5. `load` returns `None` for a missing `workspace_id` without raising
6. Round-trip save → load via SQLite produces an identical `WorkspaceStateSchema`
7. The database file and `workspaces` table are created automatically on first construction
8. Constructing a second repository against the same database path does not destroy existing data
9. `WorkspaceStorageService` and `WorkspaceRetrievalService` require zero code changes
10. `WorkspaceRepository` interface requires zero code changes
11. All new unit tests pass using isolated `tmp_path` databases
12. All existing workspace, orchestration, and upstream test suites pass without modification
13. The persistence layer contains no imports from `agents/`, `app/`, or orchestration modules
14. Logging captures operation stages and IDs without logging workspace content
