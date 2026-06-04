from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List


PRIORITY_VALUES = {"low", "medium", "high", "critical"}

PLANNER_OUTPUT_JSON_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "properties": {
        "epics": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "title": {"type": "string"},
                    "description": {"type": "string"},
                },
                "required": ["id", "title", "description"],
                "additionalProperties": False,
            },
        },
        "tasks": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "epic_id": {"type": "string"},
                    "title": {"type": "string"},
                    "description": {"type": "string"},
                    "priority": {"type": "string", "enum": sorted(PRIORITY_VALUES)},
                    "dependencies": {
                        "type": "array",
                        "items": {"type": "string"},
                    },
                    "story_points": {"type": "integer", "minimum": 1},
                    "sprint_id": {"type": "string"},
                },
                "required": [
                    "id",
                    "epic_id",
                    "title",
                    "description",
                    "priority",
                    "dependencies",
                    "story_points",
                    "sprint_id",
                ],
                "additionalProperties": False,
            },
        },
        "sprints": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "title": {"type": "string"},
                    "goal": {"type": "string"},
                    "start_date": {"type": "string"},
                    "end_date": {"type": "string"},
                },
                "required": ["id", "title", "goal", "start_date", "end_date"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["epics", "tasks", "sprints"],
    "additionalProperties": False,
}

# Backward-compatible name for Phase 1 callers that still import it.
SPRINT_PLAN_JSON_SCHEMA = PLANNER_OUTPUT_JSON_SCHEMA


@dataclass
class EpicPlan:
    id: str
    title: str
    description: str

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EpicPlan":
        return cls(
            id=str(data["id"]).strip(),
            title=str(data["title"]).strip(),
            description=str(data["description"]).strip(),
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
        }


@dataclass
class TaskPlan:
    id: str
    epic_id: str
    title: str
    description: str
    priority: str
    dependencies: List[str] = field(default_factory=list)
    story_points: int = 1
    sprint_id: str = ""

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TaskPlan":
        return cls(
            id=str(data["id"]).strip(),
            epic_id=str(data["epic_id"]).strip(),
            title=str(data["title"]).strip(),
            description=str(data["description"]).strip(),
            priority=str(data["priority"]).strip(),
            dependencies=[str(item).strip() for item in data["dependencies"]],
            story_points=int(data["story_points"]),
            sprint_id=str(data["sprint_id"]).strip(),
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "epic_id": self.epic_id,
            "title": self.title,
            "description": self.description,
            "priority": self.priority,
            "dependencies": self.dependencies,
            "story_points": self.story_points,
            "sprint_id": self.sprint_id,
        }


@dataclass
class SprintPlan:
    id: str
    title: str
    goal: str
    start_date: str
    end_date: str

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SprintPlan":
        return cls(
            id=str(data["id"]).strip(),
            title=str(data["title"]).strip(),
            goal=str(data["goal"]).strip(),
            start_date=str(data["start_date"]).strip(),
            end_date=str(data["end_date"]).strip(),
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "goal": self.goal,
            "start_date": self.start_date,
            "end_date": self.end_date,
        }


@dataclass
class PlannerOutput:
    epics: List[EpicPlan] = field(default_factory=list)
    tasks: List[TaskPlan] = field(default_factory=list)
    sprints: List[SprintPlan] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PlannerOutput":
        return cls(
            epics=[EpicPlan.from_dict(item) for item in data["epics"]],
            tasks=[TaskPlan.from_dict(item) for item in data["tasks"]],
            sprints=[SprintPlan.from_dict(item) for item in data["sprints"]],
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "epics": [epic.to_dict() for epic in self.epics],
            "tasks": [task.to_dict() for task in self.tasks],
            "sprints": [sprint.to_dict() for sprint in self.sprints],
        }
