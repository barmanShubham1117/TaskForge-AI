from dataclasses import dataclass, field
from typing import List


@dataclass
class RepairAction:
    repair_id: str
    action_type: str
    reason: str
    affected_entities: List[str] = field(default_factory=list)
