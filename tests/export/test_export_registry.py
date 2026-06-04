from __future__ import annotations

import pytest

from models.export import (
    ExportBoardPlan,
    ExportCredentialValidationResult,
    ExportCredentials,
    ExportOptions,
    ExportProvider,
    ExportProviderCapabilities,
    ExportResult,
)
from repositories.export import ExportRepositoryError, ExportRepositoryRegistry


def test_registry_resolves_registered_provider() -> None:
    repository = FakeExportRepository()
    registry = ExportRepositoryRegistry()
    registry.register(repository)

    assert registry.get(ExportProvider.TRELLO) is repository


def test_registry_rejects_unregistered_provider() -> None:
    registry = ExportRepositoryRegistry()

    with pytest.raises(ExportRepositoryError) as exc_info:
        registry.get(ExportProvider.TRELLO)

    assert exc_info.value.code == "EXPORT_PROVIDER_UNSUPPORTED"


class FakeExportRepository:
    provider = ExportProvider.TRELLO

    def capabilities(self) -> ExportProviderCapabilities:
        return ExportProviderCapabilities(provider=self.provider)

    def validate_credentials(self, credentials: ExportCredentials) -> ExportCredentialValidationResult:
        raise NotImplementedError

    def export_board(
        self,
        plan: ExportBoardPlan,
        credentials: ExportCredentials,
        options: ExportOptions,
        event_sink=None,
        export_id: str | None = None,
    ) -> ExportResult:
        raise NotImplementedError
