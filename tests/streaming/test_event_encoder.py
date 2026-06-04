from __future__ import annotations

import json

import pytest

from app.streaming.event_encoder import encode_sse_event
from models.streaming import StreamEvent


def test_encodes_event_name():
    event = _event("workflow.started")

    encoded = encode_sse_event(event)

    assert encoded.startswith("event: workflow.started\n")


def test_encodes_compact_json_data():
    event = _event("stage.started", {"stage": "planner"})

    encoded = encode_sse_event(event)
    data_line = _strip_data_prefix(encoded.splitlines()[1])

    assert " " not in data_line
    assert json.loads(data_line)["payload"] == {"stage": "planner"}


def test_includes_blank_line_terminator():
    assert encode_sse_event(_event("stream.keepalive")).endswith("\n\n")


def test_rejects_non_serializable_payloads():
    event = _event("workflow.started", {"bad": object()})

    with pytest.raises(TypeError):
        encode_sse_event(event)


def test_preserves_sequence_number():
    encoded = encode_sse_event(_event("workflow.started", sequence=7))
    payload = json.loads(_strip_data_prefix(encoded.splitlines()[1]))

    assert payload["sequence"] == 7


def _event(
    name: str,
    payload: dict | None = None,
    sequence: int = 1,
) -> StreamEvent:
    return StreamEvent(
        event=name,
        timestamp="2026-06-04T00:00:00Z",
        workspace_id="workspace-1",
        sequence=sequence,
        payload=payload or {},
    )


def _strip_data_prefix(line: str) -> str:
    prefix = "data: "
    assert line.startswith(prefix)
    return line[len(prefix):]
