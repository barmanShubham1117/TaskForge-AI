from services.workspace.repository import WorkspaceRepository
from services.workspace.retrieval_service import WorkspaceRetrievalService


class FakeWorkspaceRepository(WorkspaceRepository):
    def __init__(self) -> None:
        self.loaded_id = None
        self.exists_id = None
        self.state = None
        self.exists_result = False

    def save(self, state):
        pass

    def load(self, workspace_id):
        self.loaded_id = workspace_id
        return self.state

    def update(self, state):
        pass

    def exists(self, workspace_id):
        self.exists_id = workspace_id
        return self.exists_result


def test_get_workspace_returns_state_by_id(
    retrieval_service, storage_service, minimal_workspace_state
):
    storage_service.save_workspace(minimal_workspace_state)

    state = retrieval_service.get_workspace("ws-001")

    assert state == minimal_workspace_state


def test_get_workspace_returns_none_for_missing_id(retrieval_service):
    assert retrieval_service.get_workspace("missing") is None


def test_workspace_exists_returns_true_after_save(
    retrieval_service, storage_service, minimal_workspace_state
):
    storage_service.save_workspace(minimal_workspace_state)

    assert retrieval_service.workspace_exists("ws-001") is True


def test_workspace_exists_returns_false_before_save(retrieval_service):
    assert retrieval_service.workspace_exists("missing") is False


def test_get_workspace_delegates_to_repository(minimal_workspace_state):
    repository = FakeWorkspaceRepository()
    repository.state = minimal_workspace_state
    service = WorkspaceRetrievalService(repository=repository)

    state = service.get_workspace("ws-001")

    assert state == minimal_workspace_state
    assert repository.loaded_id == "ws-001"


def test_workspace_exists_delegates_to_repository():
    repository = FakeWorkspaceRepository()
    repository.exists_result = True
    service = WorkspaceRetrievalService(repository=repository)

    exists = service.workspace_exists("ws-001")

    assert exists is True
    assert repository.exists_id == "ws-001"
