from __future__ import annotations

from typing import Any, ClassVar

from pydantic import BaseModel, Field, field_validator


SUPPORTED_STREAM_EVENTS = {
    "workflow.started",
    "workflow.completed",
    "workflow.failed",
    "stage.started",
    "stage.completed",
    "checkpoint.passed",
    "checkpoint.failed",
    "reasoning.generated",
    "workspace.assembled",
    "workspace.persisted",
    "workspace.updated",
    "stream.keepalive",
    "export.started",
    "export.validation.passed",
    "export.validation.failed",
    "export.credentials.validated",
    "export.board.creating",
    "export.board.created",
    "export.list.creating",
    "export.list.created",
    "export.card.creating",
    "export.card.created",
    "export.card.failed",
    "export.progress",
    "export.history.updated",
    "export.completed",
    "export.failed",
    "export.cancelled",
}


class StreamEvent(BaseModel):
    event: str
    timestamp: str
    workspace_id: str | None = None
    sequence: int = Field(ge=1)
    payload: dict[str, Any] = Field(default_factory=dict)

    supported_events: ClassVar[set[str]] = SUPPORTED_STREAM_EVENTS

    @field_validator("event")
    @classmethod
    def event_must_be_supported(cls, value: str) -> str:
        if value not in SUPPORTED_STREAM_EVENTS:
            raise ValueError(f"unsupported stream event: {value}")
        return value
