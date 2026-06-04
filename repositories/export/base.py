from __future__ import annotations

from typing import Callable, Optional, Protocol

from models.export import (
    ExportBoardPlan,
    ExportCredentialValidationResult,
    ExportCredentials,
    ExportOptions,
    ExportProvider,
    ExportProviderCapabilities,
    ExportResult,
)

ExportEventSink = Callable[[str, dict, Optional[str]], object]


class ExportRepositoryError(Exception):
    def __init__(self, code: str, message: str, recoverable: bool = True) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.recoverable = recoverable


class ExportRepository(Protocol):
    provider: ExportProvider

    def capabilities(self) -> ExportProviderCapabilities:
        """Return provider capabilities without calling the external API."""

    def validate_credentials(
        self,
        credentials: ExportCredentials,
    ) -> ExportCredentialValidationResult:
        """Validate provider credentials without creating resources."""

    def export_board(
        self,
        plan: ExportBoardPlan,
        credentials: ExportCredentials,
        options: ExportOptions,
        event_sink: ExportEventSink | None = None,
        export_id: str | None = None,
    ) -> ExportResult:
        """Publish a provider-neutral board plan to the external provider."""
