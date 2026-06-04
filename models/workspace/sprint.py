from dataclasses import dataclass, field
from typing import List, Optional
from .task import Task


@dataclass
class Sprint:
    sprint_id: str
    title: str
    goal: Optional[str] = ""
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    tasks: List[Task] = field(default_factory=list)


@dataclass
class SprintPlan:
    project_name: str
    sprints: List[Sprint] = field(default_factory=list)
