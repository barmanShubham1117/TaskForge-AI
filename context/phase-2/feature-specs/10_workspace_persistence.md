# Feature Specification
# TaskForge AI — Phase 2
# Task 10: Workspace Persistence

Version: 1.0
Priority: High
Dependencies: Task 1 (Architecture Foundation), Task 5 (Planner Agent), Task 8 (Evaluation Layer), Task 9 (Validation Layer)
Owner: AI Agent

---

# Implementation Boundary

This task implements workspace persistence for TaskForge AI Phase 2.

The scope is limited to:
- Persisting `WorkspaceState` objects to disk
- Loading `WorkspaceState` objects by ID
- Updating an existing `WorkspaceState`
- Retrieving a `WorkspaceState` by ID

This is a backend-only implementation. No LLM calls. No orchestration wiring. No API endpoints. No frontend changes. No business logic inside the repository or storage layer.

Do not implement workspace listing, search, or pagination in this task.

---

# Objective

Build a self-contained workspace persistence layer using the repository pattern. The storage implementation must be replaceable without changing the repository interface or any dependent code.

The persistence layer must remain independent of the planning workflow.

---

# Success Criteria

- `WorkspaceState` is saved to disk and reloaded with structural fidelity
- `WorkspaceRepository` interface defines all four operations with no storage knowledge
- `JsonWorkspaceStorage` is the concrete storage implementation
- Swapping storage implementation requires no changes outside `services/workspace/`
- No business logic exists inside the repository or storage layer
- Workspace state round-trip (save → load) produces an identical object
- All unit tests pass
- Proper logging using `utils/logger.py`

---

# Scope

## Included

- `WorkspaceState` Pydantic model in `models/workspace/`
- `WorkspaceRepository` abstract interface in `services/workspace/`
- `JsonWorkspaceStorage` concrete implementation in `services/workspace/`
- `WorkspaceStorageService` facade in `services/workspace/`
- `WorkspaceRetrievalService` in `services/workspace/`
- Unit tests in `tests/workspace/`

## Excluded

- API endpoint wiring
- Orchestration integration
- Workspace listing or search
- Authentication or access control
- Database storage backends (future extension)
- Frontend changes
- Repair, evaluation, or validation logic

---

# Architecture Rules

## Rule 1 — Repository Pattern

The `WorkspaceRepository` is an abstract interface. It defines the contract. It holds no storage knowledge.

## Rule 2 — Replaceable Storage

`JsonWorkspaceStorage` implements `WorkspaceRepository`. Replacing it with a database-backed implementation must require zero changes to `WorkspaceStorageService`, `WorkspaceRetrievalService`, or any calling code.

## Rule 3 — No Business Logic in Persistence

The repository, storage implementation, and services must not contain any planning logic, evaluation logic, validation logic, or assignment logic. They persist and retrieve only.

## Rule 4 — Independence from Planning Workflow

The persistence layer must not import from `agents/`, `app/`, or any orchestration module. It depends only on `models/workspace/` and `utils/logger.py`.

## Rule 5 — Pydantic for Serialization

`WorkspaceState` must be a Pydantic `BaseModel` to support `.model_dump()` and `.model_validate()` for JSON serialization. The existing `dataclass`-based models are referenced as field types and converted during serialization.

---

# WorkspaceState Model

The existing `WorkspaceState` dataclass in `models/workspace/workspace_state.py` is used as the internal planning object. For persistence, a Pydantic version is required.

Create `models/workspace/workspace_state_schema.py` containing a Pydantic `WorkspaceStateSchema` that mirrors `WorkspaceState` and supports JSON serialization. The schema is used only by the persistence layer — the planning workflow continues using the existing dataclass.

The `WorkspaceStateSchema` must support the following field structure:

```python
class WorkspaceStateSchema(BaseModel):
    workspace_id: str
    metadata: WorkspaceMetadataSchema
    transcript: dict
    plan: SprintPlanSchema
    assignments: list[AssignmentSchema]
    evaluation: EvaluationSummarySchema
    warnings: list[WarningSchema]
    reasoning: list[ReasoningEventSchema]
    operations_history: list[OperationSchema]
    repair_actions: list[RepairActionSchema]
    status: WorkspaceStatusSchema
```

Field definitions correspond to existing workspace models. Nested schemas are thin Pydantic wrappers around existing dataclass structures.

## WorkspaceStatusSchema

Add `WorkspaceStatusSchema` as a new model. It captures workspace lifecycle state.

```python
class WorkspaceStatusSchema(BaseModel):
    phase: str = "idle"           # idle | planning | editing | complete | error
    last_updated: str = ""        # ISO 8601 timestamp
    error_message: str | None = None
```

`transcript` and `assignments` are not currently present as typed fields on the existing `WorkspaceState` dataclass. They are added here as persistence-layer fields to support the full target structure specified in the requirements. The planning workflow is not required to populate them in this task.

---

# Folder Structure

```
models/
└── workspace/
    ├── __init__.py
    ├── clarification.py              # existing — unchanged
    ├── evaluation.py                 # existing — unchanged
    ├── metadata.py                   # existing — unchanged
    ├── operation.py                  # existing — unchanged
    ├── reasoning.py                  # existing — unchanged
    ├── repair_action.py              # existing — unchanged
    ├── sprint.py                     # existing — unchanged
    ├── task.py                       # existing — unchanged
    ├── warning.py                    # existing — unchanged
    ├── workspace_state.py            # existing dataclass — unchanged
    └── workspace_state_schema.py     # NEW — Pydantic schema for persistence

services/
└── workspace/
    ├── __init__.py
    ├── repository.py                 # WorkspaceRepository abstract interface
    ├── json_storage.py               # JsonWorkspaceStorage concrete implementation
    ├── storage_service.py            # WorkspaceStorageService facade (save, update)
    └── retrieval_service.py          # WorkspaceRetrievalService (load by ID)

tests/
└── workspace/
    ├── __init__.py
    ├── conftest.py                   # shared fixtures
    ├── test_json_storage.py
    ├── test_storage_service.py
    └── test_retrieval_service.py

workspace_data/                       # persistence directory (gitignored)
```

---

# Models

## `models/workspace/workspace_state_schema.py`

```python
from __future__ import annotations
from pydantic import BaseModel, Field


class WorkspaceMetadataSchema(BaseModel):
    workspace_id: str
    workspace_name: str | None = None
    owner: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


class TaskSchema(BaseModel):
    task_id: str
    title: str
    description: str = ""
    assignee: str | None = None
    priority: str = "medium"
    story_points: int = 0
    dependencies: list[str] = Field(default_factory=list)
    reasoning_summary: str = ""
    confidence_score: float = 0.0


class SprintSchema(BaseModel):
    sprint_id: str
    title: str
    goal: str = ""
    start_date: str | None = None
    end_date: str | None = None
    tasks: list[TaskSchema] = Field(default_factory=list)


class SprintPlanSchema(BaseModel):
    project_name: str
    sprints: list[SprintSchema] = Field(default_factory=list)


class AssignmentSchema(BaseModel):
    task_id: str
    employee_id: str
    reasoning: str = ""


class EvaluationSummarySchema(BaseModel):
    context_relevance: float = 0.0
    assignment_confidence: float = 0.0
    retrieval_precision: float = 0.0
    sprint_balance: float = 0.0
    workload_distribution: float = 0.0


class WarningSchema(BaseModel):
    warning_id: str
    code: str
    severity: str
    message: str
    affected_entities: list[str] = Field(default_factory=list)


class ReasoningEventSchema(BaseModel):
    timestamp: str
    event_type: str
    title: str
    summary: str


class OperationSchema(BaseModel):
    operation_id: str
    operation_type: str
    payload: dict
    timestamp: str


class RepairActionSchema(BaseModel):
    repair_id: str
    action_type: str
    reason: str
    affected_entities: list[str] = Field(default_factory=list)


class WorkspaceStatusSchema(BaseModel):
    phase: str = "idle"
    last_updated: str = ""
    error_message: str | None = None


class WorkspaceStateSchema(BaseModel):
    workspace_id: str
    metadata: WorkspaceMetadataSchema
    transcript: dict = Field(default_factory=dict)
    plan: SprintPlanSchema
    assignments: list[AssignmentSchema] = Field(default_factory=list)
    evaluation: EvaluationSummarySchema = Field(default_factory=EvaluationSummarySchema)
    warnings: list[WarningSchema] = Field(default_factory=list)
    reasoning: list[ReasoningEventSchema] = Field(default_factory=list)
    operations_history: list[OperationSchema] = Field(default_factory=list)
    repair_actions: list[RepairActionSchema] = Field(default_factory=list)
    status: WorkspaceStatusSchema = Field(default_factory=WorkspaceStatusSchema)
```

The planning workflow does not import `WorkspaceStateSchema`. Only the persistence layer uses it.

---

# Repository Interface

## `services/workspace/repository.py`

```python
from abc import ABC, abstractmethod
from models.workspace.workspace_state_schema import WorkspaceStateSchema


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

### Contract Rules

- `save` persists a new workspace. Raises `WorkspacePersistenceError` if the workspace already exists.
- `load` returns the `WorkspaceStateSchema` for the given ID, or `None` if not found.
- `update` overwrites an existing workspace. Raises `WorkspacePersistenceError` if the workspace does not exist.
- `exists` returns `True` if a workspace with the given ID is stored.
- No method performs any business logic, validation, or planning decisions.

---

# Storage Implementation

## `services/workspace/json_storage.py`

Concrete implementation of `WorkspaceRepository` using JSON files on disk.

Each workspace is stored as a single JSON file:

```
workspace_data/
└── {workspace_id}.json
```

```python
import json
from pathlib import Path
from models.workspace.workspace_state_schema import WorkspaceStateSchema
from services.workspace.repository import WorkspaceRepository
from utils.logger import get_logger

logger = get_logger(__name__)

WORKSPACE_DATA_DIR = Path("workspace_data")


class JsonWorkspaceStorage(WorkspaceRepository):

    def __init__(self, storage_dir: Path = WORKSPACE_DATA_DIR) -> None:
        self._dir = storage_dir
        self._dir.mkdir(parents=True, exist_ok=True)

    def _path(self, workspace_id: str) -> Path:
        return self._dir / f"{workspace_id}.json"

    def save(self, state: WorkspaceStateSchema) -> None: ...

    def load(self, workspace_id: str) -> WorkspaceStateSchema | None: ...

    def update(self, state: WorkspaceStateSchema) -> None: ...

    def exists(self, workspace_id: str) -> bool: ...
```

### Implementation Notes

- `save` writes `state.model_dump()` as JSON. Raises `WorkspacePersistenceError` if the file already exists.
- `load` reads the JSON file and returns `WorkspaceStateSchema.model_validate(data)`. Returns `None` if the file is absent.
- `update` overwrites the JSON file. Raises `WorkspacePersistenceError` if the file does not exist.
- `exists` returns `Path.exists()` for the target file.
- All file I/O is wrapped in try/except. Failures raise `WorkspacePersistenceError` with the original cause.
- Use `json.dumps(indent=2)` for human-readable output.

---

# Storage Service

## `services/workspace/storage_service.py`

Facade for save and update operations. Receives a `WorkspaceRepository` via constructor injection.

```python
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
```

### Rules

- `WorkspaceStorageService` does not construct a `WorkspaceRepository`. It receives one.
- It does not validate workspace content. It delegates directly to the repository.
- It logs before and after each operation.

---

# Retrieval Service

## `services/workspace/retrieval_service.py`

Facade for load and existence check operations. Receives a `WorkspaceRepository` via constructor injection.

```python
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
```

### Rules

- Returns `None` when a workspace is not found. Never raises on a missing workspace.
- Does not interpret or transform the loaded `WorkspaceStateSchema`.

---

# Error Handling

Define in `services/workspace/repository.py`:

```python
class WorkspacePersistenceError(Exception):
    """Raised when a workspace persistence operation fails."""
```

### Error Rules

- `WorkspacePersistenceError` is raised by the storage implementation for file I/O failures, duplicate save attempts, and update-on-missing attempts.
- `WorkspaceStorageService` and `WorkspaceRetrievalService` do not catch `WorkspacePersistenceError`. They allow it to propagate to the caller.
- Callers (future orchestrators) are responsible for handling `WorkspacePersistenceError`.

---

# Persistence Directory

The default storage directory is `workspace_data/` at the repository root.

Add `workspace_data/` to `.gitignore`.

The directory is created automatically by `JsonWorkspaceStorage.__init__` if it does not exist.

The storage directory is configurable via the `JsonWorkspaceStorage` constructor to support test isolation.

---

# Testing Strategy

All tests use temporary directories via `tmp_path` (pytest fixture). No shared state between tests.

## `tests/workspace/conftest.py`

```python
import pytest
from pathlib import Path
from models.workspace.workspace_state_schema import (
    WorkspaceStateSchema,
    WorkspaceMetadataSchema,
    SprintPlanSchema,
    SprintSchema,
    TaskSchema,
    WorkspaceStatusSchema,
)
from services.workspace.json_storage import JsonWorkspaceStorage
from services.workspace.storage_service import WorkspaceStorageService
from services.workspace.retrieval_service import WorkspaceRetrievalService


@pytest.fixture
def minimal_workspace_state() -> WorkspaceStateSchema:
    return WorkspaceStateSchema(
        workspace_id="ws-001",
        metadata=WorkspaceMetadataSchema(workspace_id="ws-001"),
        plan=SprintPlanSchema(project_name="Test Project"),
        status=WorkspaceStatusSchema(phase="idle"),
    )


@pytest.fixture
def populated_workspace_state() -> WorkspaceStateSchema:
    task = TaskSchema(task_id="t-1", title="Implement login", assignee="alice", story_points=3)
    sprint = SprintSchema(sprint_id="s-1", title="Sprint 1", tasks=[task])
    return WorkspaceStateSchema(
        workspace_id="ws-002",
        metadata=WorkspaceMetadataSchema(workspace_id="ws-002", workspace_name="Login Feature"),
        plan=SprintPlanSchema(project_name="Auth Project", sprints=[sprint]),
        status=WorkspaceStatusSchema(phase="complete"),
    )


@pytest.fixture
def json_storage(tmp_path: Path) -> JsonWorkspaceStorage:
    return JsonWorkspaceStorage(storage_dir=tmp_path)


@pytest.fixture
def storage_service(json_storage: JsonWorkspaceStorage) -> WorkspaceStorageService:
    return WorkspaceStorageService(repository=json_storage)


@pytest.fixture
def retrieval_service(json_storage: JsonWorkspaceStorage) -> WorkspaceRetrievalService:
    return WorkspaceRetrievalService(repository=json_storage)
```

---

## `tests/workspace/test_json_storage.py`

```python
def test_save_creates_json_file(json_storage, minimal_workspace_state)
def test_save_duplicate_raises_persistence_error(json_storage, minimal_workspace_state)
def test_load_returns_workspace_state(json_storage, minimal_workspace_state)
def test_load_missing_workspace_returns_none(json_storage)
def test_update_overwrites_existing_workspace(json_storage, minimal_workspace_state)
def test_update_missing_workspace_raises_persistence_error(json_storage, minimal_workspace_state)
def test_exists_returns_true_for_saved_workspace(json_storage, minimal_workspace_state)
def test_exists_returns_false_for_missing_workspace(json_storage)
def test_round_trip_preserves_workspace_id(json_storage, populated_workspace_state)
def test_round_trip_preserves_sprint_structure(json_storage, populated_workspace_state)
def test_round_trip_preserves_task_fields(json_storage, populated_workspace_state)
def test_storage_dir_created_if_missing(tmp_path)
```

---

## `tests/workspace/test_storage_service.py`

```python
def test_save_workspace_delegates_to_repository(storage_service, minimal_workspace_state)
def test_update_workspace_delegates_to_repository(storage_service, minimal_workspace_state)
def test_save_workspace_propagates_persistence_error(storage_service, minimal_workspace_state)
def test_update_workspace_propagates_persistence_error(storage_service, minimal_workspace_state)
```

---

## `tests/workspace/test_retrieval_service.py`

```python
def test_get_workspace_returns_state_by_id(retrieval_service, storage_service, minimal_workspace_state)
def test_get_workspace_returns_none_for_missing_id(retrieval_service)
def test_workspace_exists_returns_true_after_save(retrieval_service, storage_service, minimal_workspace_state)
def test_workspace_exists_returns_false_before_save(retrieval_service)
```

---

# Logging Standards

Use `utils/logger.py` throughout.

```python
logger.info("Saving workspace: %s", workspace_id)
logger.info("Workspace saved: %s", workspace_id)
logger.info("Updating workspace: %s", workspace_id)
logger.info("Workspace updated: %s", workspace_id)
logger.info("Loading workspace: %s", workspace_id)
logger.warning("Workspace not found: %s", workspace_id)
logger.error("Failed to persist workspace %s: %s", workspace_id, error)
```

Do not log workspace content. Log IDs and operation outcomes only.

---

# Integration with Existing Models

| Existing Model | Role in This Task |
|---|---|
| `models/workspace/workspace_state.py:WorkspaceState` | Internal planning object — unchanged, not imported by persistence layer |
| `models/workspace/metadata.py:WorkspaceMetadata` | Mirrored by `WorkspaceMetadataSchema` |
| `models/workspace/sprint.py:SprintPlan`, `Sprint` | Mirrored by `SprintPlanSchema`, `SprintSchema` |
| `models/workspace/task.py:Task` | Mirrored by `TaskSchema` |
| `models/workspace/evaluation.py:EvaluationSummary` | Mirrored by `EvaluationSummarySchema` |
| `models/workspace/warning.py:Warning` | Mirrored by `WarningSchema` |
| `models/workspace/reasoning.py:ReasoningEvent` | Mirrored by `ReasoningEventSchema` |
| `models/workspace/operation.py:Operation` | Mirrored by `OperationSchema` |
| `models/workspace/repair_action.py:RepairAction` | Mirrored by `RepairActionSchema` |

The persistence layer uses Pydantic schemas exclusively. The planning layer uses dataclasses exclusively. Conversion between the two is the responsibility of future orchestration code, not this task.

---

# Implementation Checklist

- [ ] Create `models/workspace/workspace_state_schema.py` with all Pydantic schemas
- [ ] Add `WorkspaceStatusSchema` with `phase`, `last_updated`, `error_message`
- [ ] Create `services/workspace/__init__.py`
- [ ] Create `services/workspace/repository.py` with `WorkspaceRepository` and `WorkspacePersistenceError`
- [ ] Create `services/workspace/json_storage.py` with `JsonWorkspaceStorage`
- [ ] Create `services/workspace/storage_service.py` with `WorkspaceStorageService`
- [ ] Create `services/workspace/retrieval_service.py` with `WorkspaceRetrievalService`
- [ ] Create `tests/workspace/__init__.py`
- [ ] Create `tests/workspace/conftest.py` with all shared fixtures
- [ ] Write `test_json_storage.py`
- [ ] Write `test_storage_service.py`
- [ ] Write `test_retrieval_service.py`
- [ ] Add `workspace_data/` to `.gitignore`
- [ ] Confirm zero imports from `agents/`, `app/`, or orchestration modules in persistence layer

---

# Future Extensions (Out of Scope)

- SQLite or database-backed `WorkspaceRepository` implementation
- Workspace listing and pagination
- Workspace deletion
- Workspace search by metadata fields
- Versioned workspace snapshots
- Automatic `updated_at` timestamp management
- Conversion utilities between `WorkspaceState` dataclass and `WorkspaceStateSchema`

---

# Acceptance Criteria

1. `WorkspaceStateSchema` serializes and deserializes without data loss
2. `WorkspaceRepository` interface contains no storage implementation details
3. `JsonWorkspaceStorage` can be replaced by passing a different `WorkspaceRepository` to the service constructors
4. `save` raises `WorkspacePersistenceError` on duplicate workspace ID
5. `update` raises `WorkspacePersistenceError` on missing workspace ID
6. `load` returns `None` for a missing workspace ID without raising
7. Round-trip save → load produces an identical `WorkspaceStateSchema`
8. The persistence layer contains no imports from `agents/`, `app/`, or orchestration modules
9. All unit tests pass using isolated `tmp_path` directories
10. Logging captures operation stages without logging workspace content
