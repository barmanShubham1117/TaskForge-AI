from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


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


# Legacy Phase 1 shape kept for existing API and assignment flows during Phase 2 migration.
@dataclass
class Task:
    id: str
    title: str
    description: str
    story_points: int
    priority: str
    status: str = "Planned"
    assignee: Optional[str] = None
    dependencies: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Task":
        return cls(
            id=str(data.get("id", "")).strip(),
            title=str(data.get("title", "")).strip(),
            description=str(data.get("description", "")).strip(),
            story_points=int(data.get("story_points", 0)),
            priority=str(data.get("priority", "")).strip(),
            status=str(data.get("status", "Planned")).strip(),
            assignee=data.get("assignee"),
            dependencies=[str(item).strip() for item in data.get("dependencies", [])],
            tags=[str(item).strip() for item in data.get("tags", [])],
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "story_points": self.story_points,
            "priority": self.priority,
            "status": self.status,
            "assignee": self.assignee,
            "dependencies": self.dependencies,
            "tags": self.tags,
        }


@dataclass
class LegacySprint:
    sprint_name: str
    sprint_number: int
    goal: str
    start_date: str
    end_date: str
    status: str = "Planned"
    release_target: str = ""
    stakeholders: List[str] = field(default_factory=list)
    objectives: List[str] = field(default_factory=list)
    tasks: List[Task] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Dict[str, Any], sprint_number: int = 1) -> "LegacySprint":
        return cls(
            sprint_name=str(data.get("sprint_name", data.get("title", ""))).strip(),
            sprint_number=int(data.get("sprint_number", sprint_number)),
            goal=str(data.get("goal", "")).strip(),
            start_date=str(data.get("start_date", "")).strip(),
            end_date=str(data.get("end_date", "")).strip(),
            status=str(data.get("status", "Planned")).strip(),
            release_target=str(data.get("release_target", "")).strip(),
            stakeholders=[str(item).strip() for item in data.get("stakeholders", [])],
            objectives=[str(item).strip() for item in data.get("objectives", [])],
            tasks=[Task.from_dict(item) for item in data.get("tasks", [])],
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "sprint_name": self.sprint_name,
            "sprint_number": self.sprint_number,
            "goal": self.goal,
            "start_date": self.start_date,
            "end_date": self.end_date,
            "status": self.status,
            "release_target": self.release_target,
            "stakeholders": self.stakeholders,
            "objectives": self.objectives,
            "tasks": [task.to_dict() for task in self.tasks],
        }


@dataclass
class LegacySprintPlan:
    sprints: List[LegacySprint] = field(default_factory=list)
    notes: str = ""

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LegacySprintPlan":
        return cls(
            sprints=[
                LegacySprint.from_dict(item, sprint_number=index)
                for index, item in enumerate(data.get("sprints", []), start=1)
            ],
            notes=str(data.get("notes", "")).strip(),
        )

    @classmethod
    def from_planner_output(cls, output: PlannerOutput) -> "LegacySprintPlan":
        tasks_by_sprint = {sprint.id: [] for sprint in output.sprints}
        for task in output.tasks:
            tasks_by_sprint.setdefault(task.sprint_id, []).append(
                Task(
                    id=task.id,
                    title=task.title,
                    description=task.description,
                    story_points=task.story_points,
                    priority=task.priority,
                    status="Planned",
                    assignee=None,
                    dependencies=task.dependencies,
                    tags=[task.epic_id],
                )
            )

        return cls(
            sprints=[
                LegacySprint(
                    sprint_name=sprint.title,
                    sprint_number=index,
                    goal=sprint.goal,
                    start_date=sprint.start_date,
                    end_date=sprint.end_date,
                    status="Planned",
                    release_target="",
                    stakeholders=[],
                    objectives=[],
                    tasks=tasks_by_sprint.get(sprint.id, []),
                )
                for index, sprint in enumerate(output.sprints, start=1)
            ],
            notes="Generated from Phase 2 planner output.",
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "sprints": [sprint.to_dict() for sprint in self.sprints],
            "notes": self.notes,
        }


def validate_sprint_plan(data: Dict[str, Any]) -> LegacySprintPlan:
    if not isinstance(data, dict):
        raise ValueError("Sprint plan must be a JSON object")

    if {"epics", "tasks", "sprints"}.issubset(data):
        return LegacySprintPlan.from_planner_output(PlannerOutput.from_dict(data))

    return LegacySprintPlan.from_dict(data)
