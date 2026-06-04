from __future__ import annotations

from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field, SecretStr, field_validator


class ExportProvider(str, Enum):
    TRELLO = "trello"


class ExportMode(str, Enum):
    CREATE_NEW_BOARD = "CREATE_NEW_BOARD"
    APPEND_TO_EXISTING_BOARD = "APPEND_TO_EXISTING_BOARD"
    DRY_RUN = "DRY_RUN"


class ExportStatus(str, Enum):
    PENDING = "pending"
    VALIDATING = "validating"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    PARTIAL_SUCCESS = "partial_success"
    FAILED = "failed"
    CANCELLED = "cancelled"
    VALIDATION_FAILED = "validation_failed"


class ExportFailurePolicy(str, Enum):
    FAIL_FAST = "fail_fast"
    CONTINUE_CARDS = "continue_cards"


class ExportError(BaseModel):
    code: str
    message: str
    target: dict[str, Any] = Field(default_factory=dict)
    recoverable: bool = True


class ExportProviderCapabilities(BaseModel):
    provider: ExportProvider
    supports_create_board: bool = True
    supports_existing_board: bool = False
    supports_labels: bool = True
    supports_card_links: bool = True


class TrelloCredentials(BaseModel):
    api_key: SecretStr
    token: SecretStr

    @field_validator("api_key", "token")
    @classmethod
    def secret_must_not_be_blank(cls, value: SecretStr) -> SecretStr:
        if not value.get_secret_value().strip():
            raise ValueError("credential value is required")
        return value


ExportCredentials = TrelloCredentials


class TrelloExportOptions(BaseModel):
    board_name: str | None = None
    include_reasoning_summary: bool = True
    include_dependencies: bool = True
    include_story_points: bool = True
    include_priority: bool = True
    include_assignee: bool = True
    card_label_strategy: Literal["none", "priority"] = "priority"
    failure_policy: ExportFailurePolicy = ExportFailurePolicy.CONTINUE_CARDS
    idempotency_key: str | None = None

    @field_validator("board_name")
    @classmethod
    def board_name_length(cls, value: str | None) -> str | None:
        if value is None:
            return value
        cleaned = value.strip()
        if len(cleaned) > 128:
            raise ValueError("board_name must be 128 characters or fewer")
        return cleaned or None

    @field_validator("idempotency_key")
    @classmethod
    def idempotency_key_length(cls, value: str | None) -> str | None:
        if value is not None and len(value.strip()) > 128:
            raise ValueError("idempotency_key must be 128 characters or fewer")
        return value.strip() if value else value


ExportOptions = TrelloExportOptions


class ExportCredentialValidationResult(BaseModel):
    valid: bool
    provider: ExportProvider
    account_name: str | None = None
    errors: list[ExportError] = Field(default_factory=list)


class ExportValidationCheck(BaseModel):
    code: str
    status: Literal["passed", "warning", "failed"]
    message: str
    target: dict[str, Any] = Field(default_factory=dict)


class ExportValidationResult(BaseModel):
    ready: bool
    checks: list[ExportValidationCheck] = Field(default_factory=list)
    warnings: list[ExportError] = Field(default_factory=list)
    errors: list[ExportError] = Field(default_factory=list)
    preview: dict[str, Any] = Field(default_factory=dict)


class ExportCardPlan(BaseModel):
    task_id: str
    sprint_id: str
    title: str
    description: str
    labels: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class ExportListPlan(BaseModel):
    sprint_id: str
    name: str
    cards: list[ExportCardPlan] = Field(default_factory=list)


class ExportBoardPlan(BaseModel):
    workspace_id: str
    provider: ExportProvider
    mode: ExportMode
    name: str
    description: str
    lists: list[ExportListPlan] = Field(default_factory=list)


class ExportBoardResult(BaseModel):
    id: str
    name: str
    url: str | None = None


class ExportListResult(BaseModel):
    sprint_id: str
    external_list_id: str
    name: str


class ExportCardResult(BaseModel):
    task_id: str
    sprint_id: str
    external_card_id: str
    url: str | None = None


class ExportSummary(BaseModel):
    sprints_total: int = 0
    sprints_exported: int = 0
    tasks_total: int = 0
    cards_created: int = 0
    cards_failed: int = 0


class ExportResult(BaseModel):
    export_id: str
    provider: ExportProvider
    status: ExportStatus
    board: ExportBoardResult | None = None
    lists: list[ExportListResult] = Field(default_factory=list)
    cards: list[ExportCardResult] = Field(default_factory=list)
    summary: ExportSummary = Field(default_factory=ExportSummary)
    errors: list[ExportError] = Field(default_factory=list)
    started_at: str
    completed_at: str | None = None


class ExportHistoryRecord(BaseModel):
    export_id: str
    provider: ExportProvider
    status: ExportStatus
    mode: ExportMode
    started_at: str
    completed_at: str | None = None
    board: ExportBoardResult | None = None
    summary: ExportSummary
    errors: list[ExportError] = Field(default_factory=list)
