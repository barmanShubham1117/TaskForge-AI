from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from models.export import (
    ExportHistoryRecord,
    ExportMode,
    ExportProvider,
    ExportResult,
    TrelloCredentials,
    TrelloExportOptions,
)


class TrelloExportRequest(BaseModel):
    provider: ExportProvider = ExportProvider.TRELLO
    mode: ExportMode = ExportMode.CREATE_NEW_BOARD
    credentials: TrelloCredentials
    options: TrelloExportOptions = Field(default_factory=TrelloExportOptions)


class TrelloExportValidateRequest(BaseModel):
    provider: ExportProvider = ExportProvider.TRELLO
    mode: ExportMode = ExportMode.CREATE_NEW_BOARD
    credentials: TrelloCredentials | None = None
    options: TrelloExportOptions = Field(default_factory=TrelloExportOptions)
    validate_credentials: bool = True


class ApiErrorResponse(BaseModel):
    code: str
    message: str
    target: dict[str, Any] = Field(default_factory=dict)
    recoverable: bool = True


class ExportApiResponse(BaseModel):
    success: bool
    data: ExportResult | None = None
    warnings: list[Any] = Field(default_factory=list)
    errors: list[ApiErrorResponse] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class ExportValidationApiResponse(BaseModel):
    success: bool
    data: dict[str, Any] | None = None
    warnings: list[Any] = Field(default_factory=list)
    errors: list[ApiErrorResponse] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class ExportHistoryApiResponse(BaseModel):
    success: bool
    data: dict[str, Any] | None = None
    warnings: list[Any] = Field(default_factory=list)
    errors: list[ApiErrorResponse] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
