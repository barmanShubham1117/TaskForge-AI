from dataclasses import dataclass
from typing import Any, Dict


@dataclass
class StreamEvent:
    event: str
    timestamp: str
    payload: Dict[str, Any]
