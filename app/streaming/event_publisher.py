from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from models.streaming import StreamEvent
from utils.logger import get_logger

logger = get_logger(__name__)


class StreamEventPublisher:
    """Create ordered stream events without knowing pipeline internals."""

    def __init__(self) -> None:
        self._sequence = 0

    def emit(
        self,
        event: str,
        payload: dict[str, Any],
        workspace_id: str | None = None,
    ) -> StreamEvent:
        self._sequence += 1
        stream_event = StreamEvent(
            event=event,
            timestamp=_utc_now(),
            workspace_id=workspace_id,
            sequence=self._sequence,
            payload=payload,
        )
        logger.info(
            "SSE event emitted - workspace_id=%s event=%s sequence=%s",
            workspace_id,
            event,
            stream_event.sequence,
        )
        return stream_event

    def keepalive(self, workspace_id: str | None = None) -> StreamEvent:
        return self.emit(
            event="stream.keepalive",
            payload={"status": "alive"},
            workspace_id=workspace_id,
        )


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
