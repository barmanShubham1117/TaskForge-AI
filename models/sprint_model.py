from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

SPRINT_PLAN_JSON_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "properties": {
        "sprints": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "sprint_name": {"type": "string"},
                    "sprint_number": {"type": "integer"},
                    "goal": {"type": "string"},
                    "start_date": {"type": "string"},
                    "end_date": {"type": "string"},
                    "status": {"type": "string"},
                    "release_target": {"type": "string"},
                    "stakeholders": {
                        "type": "array",
                        "items": {"type": "string"}
                    },
                    "objectives": {
                        "type": "array",
                        "items": {"type": "string"}
                    },
                    "tasks": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "id": {"type": "string"},
                                "title": {"type": "string"},
                                "description": {"type": "string"},
                                "story_points": {"type": "integer"},
                                "priority": {"type": "string"},
                                "status": {"type": "string"},
                                "assignee": {"type": ["string", "null"]},
                                "dependencies": {
                                    "type": "array",
                                    "items": {"type": "string"}
                                },
                                "tags": {
                                    "type": "array",
                                    "items": {"type": "string"}
                                }
                            },
                            "required": ["id", "title", "description", "story_points", "priority", "status", "assignee", "dependencies", "tags"],
                            "additionalProperties": False
                        }
                    },
                    "risks": {
                        "type": "array",
                        "items": {"type": "string"}
                    },
                    "assumptions": {
                        "type": "array",
                        "items": {"type": "string"}
                    },
                    "metrics": {
                        "type": "array",
                        "items": {"type": "string"}
                    }
                },
                "required": ["sprint_name", "sprint_number", "goal", "start_date", "end_date", "status", "release_target", "stakeholders", "objectives", "tasks", "risks", "assumptions", "metrics"],
                "additionalProperties": False
            }
        },
        "notes": {"type": "string"}
    },
    "required": ["sprints", "notes"],
    "additionalProperties": False
}


@dataclass
class Task:
    id: str
    title: str
    description: str
    story_points: int
    priority: str
    status: str
    assignee: Optional[str]
    dependencies: List[str]
    tags: List[str]

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Task":
        return cls(
            id=str(data.get("id", "")).strip(),
            title=str(data.get("title", "")).strip(),
            description=str(data.get("description", "")).strip(),
            story_points=int(data.get("story_points", 0)),
            priority=str(data.get("priority", "")).strip(),
            status=str(data.get("status", "")).strip(),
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
class Sprint:
    sprint_name: str
    sprint_number: int
    goal: str
    start_date: str
    end_date: str
    status: str
    release_target: str
    stakeholders: List[str] = field(default_factory=list)
    objectives: List[str] = field(default_factory=list)
    tasks: List[Task] = field(default_factory=list)
    risks: List[str] = field(default_factory=list)
    assumptions: List[str] = field(default_factory=list)
    metrics: List[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Sprint":
        return cls(
            sprint_name=str(data.get("sprint_name", "")).strip(),
            sprint_number=int(data.get("sprint_number", 0)),
            goal=str(data.get("goal", "")).strip(),
            start_date=str(data.get("start_date", "")).strip(),
            end_date=str(data.get("end_date", "")).strip(),
            status=str(data.get("status", "")).strip(),
            release_target=str(data.get("release_target", "")).strip(),
            stakeholders=[str(item).strip() for item in data.get("stakeholders", [])],
            objectives=[str(item).strip() for item in data.get("objectives", [])],
            tasks=[Task.from_dict(item) for item in data.get("tasks", [])],
            risks=[str(item).strip() for item in data.get("risks", [])],
            assumptions=[str(item).strip() for item in data.get("assumptions", [])],
            metrics=[str(item).strip() for item in data.get("metrics", [])],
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
            "risks": self.risks,
            "assumptions": self.assumptions,
            "metrics": self.metrics,
        }


@dataclass
class SprintPlan:
    sprints: List[Sprint] = field(default_factory=list)
    notes: str = ""

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SprintPlan":
        return cls(
            sprints=[Sprint.from_dict(item) for item in data.get("sprints", [])],
            notes=str(data.get("notes", "")).strip(),
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "sprints": [sprint.to_dict() for sprint in self.sprints],
            "notes": self.notes,
        }


def _validate_string_list(name: str, values: Any) -> None:
    if not isinstance(values, list):
        raise ValueError(f"{name} must be a list of strings")
    for item in values:
        if not isinstance(item, str):
            raise ValueError(f"{name} entries must be strings")


def validate_sprint_plan(data: Dict[str, Any]) -> SprintPlan:
    if not isinstance(data, dict):
        raise ValueError("Sprint plan must be a JSON object")

    if "sprints" not in data or not isinstance(data["sprints"], list):
        raise ValueError("Sprint plan must include a 'sprints' list")
    if "notes" not in data or not isinstance(data["notes"], str):
        raise ValueError("Sprint plan must include a 'notes' field")

    sprints = []
    for sprint_index, sprint_payload in enumerate(data["sprints"], start=1):
        if not isinstance(sprint_payload, dict):
            raise ValueError(f"Sprint entry {sprint_index} must be an object")

        required_sprint_fields = [
            "sprint_name", "sprint_number", "goal", "start_date", "end_date", "status",
            "release_target", "stakeholders", "objectives", "tasks", "risks", "assumptions", "metrics",
        ]
        for field_name in required_sprint_fields:
            if field_name not in sprint_payload:
                raise ValueError(f"Sprint entry {sprint_index} missing required field '{field_name}'")

        _validate_string_list(f"Sprint {sprint_index} stakeholders", sprint_payload["stakeholders"])
        _validate_string_list(f"Sprint {sprint_index} objectives", sprint_payload["objectives"])
        _validate_string_list(f"Sprint {sprint_index} risks", sprint_payload["risks"])
        _validate_string_list(f"Sprint {sprint_index} assumptions", sprint_payload["assumptions"])
        _validate_string_list(f"Sprint {sprint_index} metrics", sprint_payload["metrics"])

        if not isinstance(sprint_payload["tasks"], list):
            raise ValueError(f"Sprint {sprint_index} tasks must be a list")

        tasks = []
        for task_index, task_payload in enumerate(sprint_payload["tasks"], start=1):
            if not isinstance(task_payload, dict):
                raise ValueError(f"Sprint {sprint_index} task {task_index} must be an object")
            task = Task.from_dict(task_payload)
            if not task.id:
                raise ValueError(f"Sprint {sprint_index} task {task_index} must include an 'id'")
            tasks.append(task)

        sprint_payload = dict(sprint_payload)
        sprint_payload["tasks"] = [task.to_dict() for task in tasks]
        sprints.append(Sprint.from_dict(sprint_payload))

    plan = SprintPlan(sprints=sprints, notes=str(data["notes"]).strip())
    if not plan.sprints:
        raise ValueError("Sprint plan must include at least one sprint")

    try:
        datetime.fromisoformat(plan.sprints[0].start_date)
        datetime.fromisoformat(plan.sprints[0].end_date)
    except ValueError:
        raise ValueError("Sprint dates must use ISO format YYYY-MM-DD")

    return plan
