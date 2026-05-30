from dataclasses import dataclass


@dataclass
class ReasoningEvent:
    timestamp: str
    event_type: str
    title: str
    summary: str
