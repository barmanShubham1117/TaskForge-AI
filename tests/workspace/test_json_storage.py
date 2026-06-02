from pathlib import Path

import pytest

from models.workspace.workspace_state_schema import (
    SprintPlanSchema,
    WorkspaceMetadataSchema,
    WorkspaceStateSchema,
)
from services.workspace.json_storage import JsonWorkspaceStorage
from services.workspace.repository import WorkspacePersistenceError


def test_save_creates_json_file(json_storage, minimal_workspace_state):
    json_storage.save(minimal_workspace_state)

    assert (json_storage._dir / "ws-001.json").exists()


def test_save_duplicate_raises_persistence_error(
    json_storage, minimal_workspace_state
):
    json_storage.save(minimal_workspace_state)

    with pytest.raises(WorkspacePersistenceError):
        json_storage.save(minimal_workspace_state)


def test_load_returns_workspace_state(json_storage, minimal_workspace_state):
    json_storage.save(minimal_workspace_state)

    loaded = json_storage.load("ws-001")

    assert loaded == minimal_workspace_state


def test_load_missing_workspace_returns_none(json_storage):
    assert json_storage.load("missing") is None


def test_update_overwrites_existing_workspace(json_storage, minimal_workspace_state):
    json_storage.save(minimal_workspace_state)
    updated_state = minimal_workspace_state.model_copy(
        update={"plan": SprintPlanSchema(project_name="Updated Project")}
    )

    json_storage.update(updated_state)
    loaded = json_storage.load("ws-001")

    assert loaded == updated_state


def test_update_missing_workspace_raises_persistence_error(
    json_storage, minimal_workspace_state
):
    with pytest.raises(WorkspacePersistenceError):
        json_storage.update(minimal_workspace_state)


def test_exists_returns_true_for_saved_workspace(
    json_storage, minimal_workspace_state
):
    json_storage.save(minimal_workspace_state)

    assert json_storage.exists("ws-001") is True


def test_exists_returns_false_for_missing_workspace(json_storage):
    assert json_storage.exists("missing") is False


def test_workspace_id_cannot_escape_storage_dir(json_storage):
    with pytest.raises(WorkspacePersistenceError):
        json_storage.exists("../outside")


def test_round_trip_preserves_workspace_id(json_storage, populated_workspace_state):
    json_storage.save(populated_workspace_state)

    loaded = json_storage.load("ws-002")

    assert loaded is not None
    assert loaded.workspace_id == populated_workspace_state.workspace_id


def test_round_trip_preserves_sprint_structure(
    json_storage, populated_workspace_state
):
    json_storage.save(populated_workspace_state)

    loaded = json_storage.load("ws-002")

    assert loaded is not None
    assert loaded.plan == populated_workspace_state.plan


def test_round_trip_preserves_task_fields(json_storage, populated_workspace_state):
    json_storage.save(populated_workspace_state)

    loaded = json_storage.load("ws-002")

    assert loaded is not None
    assert loaded.plan.sprints[0].tasks[0] == populated_workspace_state.plan.sprints[0].tasks[0]


def test_round_trip_preserves_complete_workspace_object(
    json_storage, populated_workspace_state
):
    json_storage.save(populated_workspace_state)

    loaded = json_storage.load("ws-002")

    assert loaded == populated_workspace_state


def test_storage_dir_created_if_missing(tmp_path: Path):
    storage_dir = tmp_path / "nested" / "workspace_data"

    JsonWorkspaceStorage(storage_dir=storage_dir)

    assert storage_dir.exists()


def test_load_invalid_json_raises_persistence_error(tmp_path: Path):
    storage = JsonWorkspaceStorage(storage_dir=tmp_path)
    (tmp_path / "broken.json").write_text("{", encoding="utf-8")

    with pytest.raises(WorkspacePersistenceError):
        storage.load("broken")


def test_load_schema_mismatch_raises_persistence_error(tmp_path: Path):
    storage = JsonWorkspaceStorage(storage_dir=tmp_path)
    (tmp_path / "invalid.json").write_text(
        '{"workspace_id": "invalid"}',
        encoding="utf-8",
    )

    with pytest.raises(WorkspacePersistenceError):
        storage.load("invalid")


def test_storage_accepts_independent_workspace_state_schema(tmp_path: Path):
    storage = JsonWorkspaceStorage(storage_dir=tmp_path)
    state = WorkspaceStateSchema(
        workspace_id="ws-schema",
        metadata=WorkspaceMetadataSchema(workspace_id="ws-schema"),
        plan=SprintPlanSchema(project_name="Schema Only"),
    )

    storage.save(state)

    assert storage.load("ws-schema") == state
