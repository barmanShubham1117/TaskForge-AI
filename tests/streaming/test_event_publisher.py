from __future__ import annotations

from datetime import datetime

from app.streaming.event_publisher import StreamEventPublisher


def test_first_event_has_sequence_one():
    publisher = StreamEventPublisher()

    event = publisher.emit("workflow.started", {}, "workspace-1")

    assert event.sequence == 1


def test_sequence_increments_per_emitted_event():
    publisher = StreamEventPublisher()

    first = publisher.emit("workflow.started", {}, "workspace-1")
    second = publisher.emit("stage.started", {}, "workspace-1")

    assert first.sequence == 1
    assert second.sequence == 2


def test_timestamp_is_iso_8601_utc():
    event = StreamEventPublisher().emit("workflow.started", {}, "workspace-1")

    parsed = datetime.fromisoformat(event.timestamp.replace("Z", "+00:00"))

    assert event.timestamp.endswith("Z")
    assert parsed.tzinfo is not None


def test_workspace_id_is_included_when_provided():
    event = StreamEventPublisher().emit("workflow.started", {}, "workspace-1")

    assert event.workspace_id == "workspace-1"


def test_keepalive_emits_stream_keepalive():
    event = StreamEventPublisher().keepalive("workspace-1")

    assert event.event == "stream.keepalive"
    assert event.payload == {"status": "alive"}


def test_payload_is_stored_unchanged():
    payload = {"stage": "planner"}

    event = StreamEventPublisher().emit("stage.started", payload, "workspace-1")

    assert event.payload == payload
