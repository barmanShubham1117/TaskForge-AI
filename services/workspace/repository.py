from __future__ import annotations

from abc import ABC, abstractmethod

from models.workspace.workspace_state_schema import (
    WorkspaceStateSchema,
    WorkspaceSummarySchema,
)


class WorkspacePersistenceError(Exception):
    """Raised when a workspace persistence operation fails."""


class WorkspaceRepository(ABC):
    @abstractmethod
    def save(self, state: WorkspaceStateSchema) -> None:
        """Persist a new workspace state."""

    @abstractmethod
    def load(self, workspace_id: str) -> WorkspaceStateSchema | None:
        """Load a workspace state by ID."""

    @abstractmethod
    def update(self, state: WorkspaceStateSchema) -> None:
        """Overwrite an existing workspace state."""

    @abstractmethod
    def exists(self, workspace_id: str) -> bool:
        """Return whether a workspace state exists."""

    @abstractmethod
    def list(self) -> list[WorkspaceSummarySchema]:
        """Return lightweight workspace summaries ordered newest first."""
