from dataclasses import dataclass
from typing import Any, Dict


@dataclass
class Operation:
    operation_id: str
    operation_type: str
    payload: Dict[str, Any]
    timestamp: str
