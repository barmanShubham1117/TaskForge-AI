import json
import sqlite3
from pathlib import Path

import pytest

from models.workspace.workspace_state_schema import (
    SprintPlanSchema,
    WorkspaceStateSchema,
)
from services.workspace.repository import WorkspacePersistenceError
from services.workspace.retrieval_service import WorkspaceRetrievalService
from services.workspace.serializers import deserialize, serialize
from services.workspace.sqlite_repository import SqliteWorkspaceRepository
from services.workspace.storage_service import WorkspaceStorageService


def _repository(tmp_path: Path) -> SqliteWorkspaceRepository:
    return SqliteWorkspaceRepository(db_path=tmp_path / "workspaces.db")


def test_save_creates_row_in_database(tmp_path, minimal_workspace_state):
    repository = _repository(tmp_path)

    repository.save(minimal_workspace_state)

    with sqlite3.connect(tmp_path / "workspaces.db") as connection:
        row = connection.execute(
            "SELECT workspace_id FROM workspaces WHERE workspace_id = ?",
            ("ws-001",),
        ).fetchone()
    assert row == ("ws-001",)


def test_save_duplicate_raises_persistence_error(tmp_path, minimal_workspace_state):
    repository = _repository(tmp_path)
    repository.save(minimal_workspace_state)

    with pytest.raises(WorkspacePersistenceError):
        repository.save(minimal_workspace_state)


def test_load_returns_workspace_state(tmp_path, minimal_workspace_state):
    repository = _repository(tmp_path)
    repository.save(minimal_workspace_state)

    loaded = repository.load("ws-001")

    assert loaded == minimal_workspace_state


def test_load_missing_workspace_returns_none(tmp_path):
    repository = _repository(tmp_path)

    assert repository.load("missing") is None


def test_update_overwrites_existing_workspace(tmp_path, minimal_workspace_state):
    repository = _repository(tmp_path)
    repository.save(minimal_workspace_state)
    updated_state = minimal_workspace_state.model_copy(
        update={"plan": SprintPlanSchema(project_name="Updated Project")}
    )

    repository.update(updated_state)
    loaded = repository.load("ws-001")

    assert loaded == updated_state


def test_update_missing_workspace_raises_persistence_error(
    tmp_path, minimal_workspace_state
):
    repository = _repository(tmp_path)

    with pytest.raises(WorkspacePersistenceError):
        repository.update(minimal_workspace_state)


def test_exists_returns_true_for_saved_workspace(tmp_path, minimal_workspace_state):
    repository = _repository(tmp_path)
    repository.save(minimal_workspace_state)

    assert repository.exists("ws-001") is True


def test_exists_returns_false_for_missing_workspace(tmp_path):
    repository = _repository(tmp_path)

    assert repository.exists("missing") is False


def test_list_returns_empty_for_no_workspaces(tmp_path):
    repository = _repository(tmp_path)

    assert repository.list() == []


def test_list_returns_summaries_ordered_by_updated_at(
    tmp_path, minimal_workspace_state, populated_workspace_state
):
    repository = _repository(tmp_path)
    repository.save(minimal_workspace_state)
    repository.save(populated_workspace_state)

    summaries = repository.list()

    assert [summary.workspace_id for summary in summaries] == ["ws-002", "ws-001"]
    assert summaries[0].workspace_name == "Login Feature"
    assert summaries[0].project_name == "Auth Project"
    assert summaries[0].created_at == "2026-06-02T09:00:00Z"
    assert summaries[0].updated_at == "2026-06-02T10:00:00Z"
    assert summaries[0].status_phase == "complete"


def test_list_summary_counts_sprints_tasks_and_warnings(
    tmp_path, populated_workspace_state
):
    repository = _repository(tmp_path)
    repository.save(populated_workspace_state)

    summary = repository.list()[0]

    assert summary.sprint_count == 1
    assert summary.task_count == 1
    assert summary.warning_count == 1


def test_round_trip_preserves_workspace_id(tmp_path, populated_workspace_state):
    repository = _repository(tmp_path)
    repository.save(populated_workspace_state)

    loaded = repository.load("ws-002")

    assert loaded is not None
    assert loaded.workspace_id == populated_workspace_state.workspace_id


def test_round_trip_preserves_sprint_structure(tmp_path, populated_workspace_state):
    repository = _repository(tmp_path)
    repository.save(populated_workspace_state)

    loaded = repository.load("ws-002")

    assert loaded is not None
    assert loaded.plan == populated_workspace_state.plan


def test_round_trip_preserves_task_fields(tmp_path, populated_workspace_state):
    repository = _repository(tmp_path)
    repository.save(populated_workspace_state)

    loaded = repository.load("ws-002")

    assert loaded is not None
    assert (
        loaded.plan.sprints[0].tasks[0]
        == populated_workspace_state.plan.sprints[0].tasks[0]
    )


def test_round_trip_preserves_complete_workspace_object(
    tmp_path, populated_workspace_state
):
    repository = _repository(tmp_path)
    repository.save(populated_workspace_state)

    loaded = repository.load("ws-002")

    assert loaded == populated_workspace_state


def test_database_file_created_on_init(tmp_path):
    db_path = tmp_path / "nested" / "workspaces.db"

    SqliteWorkspaceRepository(db_path=db_path)

    assert db_path.exists()


def test_workspaces_table_created_on_init(tmp_path):
    db_path = tmp_path / "workspaces.db"

    SqliteWorkspaceRepository(db_path=db_path)

    with sqlite3.connect(db_path) as connection:
        row = connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table' AND name = 'workspaces'
            """
        ).fetchone()
    assert row == ("workspaces",)


def test_init_is_idempotent_on_second_construction(tmp_path, minimal_workspace_state):
    db_path = tmp_path / "workspaces.db"
    first_repository = SqliteWorkspaceRepository(db_path=db_path)
    first_repository.save(minimal_workspace_state)

    second_repository = SqliteWorkspaceRepository(db_path=db_path)

    assert second_repository.load("ws-001") == minimal_workspace_state


def test_serialize_produces_valid_json_string(minimal_workspace_state):
    state_json = serialize(minimal_workspace_state)

    data = json.loads(state_json)

    assert isinstance(state_json, str)
    assert data["workspace_id"] == "ws-001"


def test_deserialize_restores_workspace_state(minimal_workspace_state):
    state_json = serialize(minimal_workspace_state)

    state = deserialize(state_json, "ws-001")

    assert state == minimal_workspace_state


def test_serialize_deserialize_round_trip(populated_workspace_state):
    state_json = serialize(populated_workspace_state)

    state = deserialize(state_json, "ws-002")

    assert state == populated_workspace_state


def test_deserialize_invalid_json_raises_persistence_error():
    with pytest.raises(WorkspacePersistenceError):
        deserialize("{", "broken")


def test_deserialize_schema_mismatch_raises_persistence_error():
    with pytest.raises(WorkspacePersistenceError):
        deserialize('{"workspace_id": "invalid"}', "invalid")


def test_storage_service_save_with_sqlite_repository(
    tmp_path, minimal_workspace_state
):
    repository = _repository(tmp_path)
    service = WorkspaceStorageService(repository=repository)

    service.save_workspace(minimal_workspace_state)

    assert repository.load("ws-001") == minimal_workspace_state


def test_retrieval_service_get_workspace_with_sqlite_repository(
    tmp_path, minimal_workspace_state
):
    repository = _repository(tmp_path)
    storage_service = WorkspaceStorageService(repository=repository)
    retrieval_service = WorkspaceRetrievalService(repository=repository)
    storage_service.save_workspace(minimal_workspace_state)

    state = retrieval_service.get_workspace("ws-001")

    assert state == minimal_workspace_state


def test_storage_service_update_with_sqlite_repository(
    tmp_path, minimal_workspace_state
):
    repository = _repository(tmp_path)
    service = WorkspaceStorageService(repository=repository)
    service.save_workspace(minimal_workspace_state)
    updated_state = minimal_workspace_state.model_copy(
        update={"plan": SprintPlanSchema(project_name="Updated Project")}
    )

    service.update_workspace(updated_state)

    assert repository.load("ws-001") == updated_state


def test_load_invalid_row_json_raises_persistence_error(tmp_path):
    repository = _repository(tmp_path)
    with sqlite3.connect(tmp_path / "workspaces.db") as connection:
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
            ("broken", "{", "2026-06-02T00:00:00Z", "2026-06-02T00:00:00Z"),
        )

    with pytest.raises(WorkspacePersistenceError):
        repository.load("broken")


def test_load_schema_mismatch_row_raises_persistence_error(tmp_path):
    repository = _repository(tmp_path)
    with sqlite3.connect(tmp_path / "workspaces.db") as connection:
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
            (
                "invalid",
                '{"workspace_id": "invalid"}',
                "2026-06-02T00:00:00Z",
                "2026-06-02T00:00:00Z",
            ),
        )

    with pytest.raises(WorkspacePersistenceError):
        repository.load("invalid")


def test_repository_raises_persistence_error_on_database_failure(
    tmp_path, minimal_workspace_state
):
    repository = _repository(tmp_path)
    repository._db_path = tmp_path / "missing" / "workspaces.db"

    with pytest.raises(WorkspacePersistenceError):
        repository.save(minimal_workspace_state)
