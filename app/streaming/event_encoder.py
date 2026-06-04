from __future__ import annotations

import json

from models.streaming import StreamEvent


def encode_sse_event(event: StreamEvent) -> str:
    data = event.model_dump()
    encoded = json.dumps(data, separators=(",", ":"), ensure_ascii=False)
    return f"event: {event.event}\ndata: {encoded}\n\n"
