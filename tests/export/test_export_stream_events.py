from __future__ import annotations

from app.streaming.event_publisher import StreamEventPublisher


def test_export_stream_events_are_supported() -> None:
    event = StreamEventPublisher().emit(
        "export.started",
        {"export_id": "export-1", "provider": "trello"},
        "workspace-1",
    )

    assert event.event == "export.started"
    assert event.workspace_id == "workspace-1"
