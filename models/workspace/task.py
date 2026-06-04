from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Task:
    task_id: str
    title: str
    description: Optional[str] = ""
    assignee: Optional[str] = None
    priority: Optional[str] = "medium"
    story_points: Optional[int] = 0
    dependencies: List[str] = field(default_factory=list)
    reasoning_summary: Optional[str] = ""
    confidence_score: Optional[float] = 0.0
