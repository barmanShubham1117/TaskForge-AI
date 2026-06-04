from __future__ import annotations

from models.export import ExportProvider
from repositories.export.base import ExportRepository, ExportRepositoryError


class ExportRepositoryRegistry:
    def __init__(self) -> None:
        self._repositories: dict[ExportProvider, ExportRepository] = {}

    def register(self, repository: ExportRepository) -> None:
        self._repositories[repository.provider] = repository

    def get(self, provider: ExportProvider) -> ExportRepository:
        repository = self._repositories.get(provider)
        if repository is None:
            raise ExportRepositoryError(
                code="EXPORT_PROVIDER_UNSUPPORTED",
                message=f"Export provider is not registered: {provider.value}",
            )
        return repository
