from dataclasses import dataclass, field
from typing import List


@dataclass
class Warning:
    warning_id: str
    code: str
    severity: str
    message: str
    affected_entities: List[str] = field(default_factory=list)
