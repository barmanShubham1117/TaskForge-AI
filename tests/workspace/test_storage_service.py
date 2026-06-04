import pytest

from services.workspace.repository import WorkspacePersistenceError, WorkspaceRepository
from services.workspace.storage_service import WorkspaceStorageService


class FakeWorkspaceRepository(WorkspaceRepository):
    def __init__(self) -> None:
        self.saved_state = None
        self.updated_state = None
        self.raise_on_save = False
        self.raise_on_update = False

    def save(self, state):
        if self.raise_on_save:
            raise WorkspacePersistenceError("save failed")
        self.saved_state = state

    def load(self, workspace_id):
        return None

    def update(self, state):
        if self.raise_on_update:
            raise WorkspacePersistenceError("update failed")
        self.updated_state = state

    def exists(self, workspace_id):
        return False

    def list(self):
        return []


def test_save_workspace_delegates_to_repository(minimal_workspace_state):
    repository = FakeWorkspaceRepository()
    service = WorkspaceStorageService(repository=repository)

    service.save_workspace(minimal_workspace_state)

    assert repository.saved_state == minimal_workspace_state


def test_update_workspace_delegates_to_repository(minimal_workspace_state):
    repository = FakeWorkspaceRepository()
    service = WorkspaceStorageService(repository=repository)

    service.update_workspace(minimal_workspace_state)

    assert repository.updated_state == minimal_workspace_state


def test_save_workspace_propagates_persistence_error(minimal_workspace_state):
    repository = FakeWorkspaceRepository()
    repository.raise_on_save = True
    service = WorkspaceStorageService(repository=repository)

    with pytest.raises(WorkspacePersistenceError):
        service.save_workspace(minimal_workspace_state)


def test_update_workspace_propagates_persistence_error(minimal_workspace_state):
    repository = FakeWorkspaceRepository()
    repository.raise_on_update = True
    service = WorkspaceStorageService(repository=repository)

    with pytest.raises(WorkspacePersistenceError):
        service.update_workspace(minimal_workspace_state)
