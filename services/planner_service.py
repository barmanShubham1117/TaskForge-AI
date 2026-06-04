from __future__ import annotations

import json
from typing import Any, Dict, TYPE_CHECKING

from models.sprint_model import PLANNER_OUTPUT_JSON_SCHEMA, PRIORITY_VALUES, PlannerOutput
from utils.logger import get_logger

if TYPE_CHECKING:
    from services.llm_service import LLMService


class PlannerSchemaError(ValueError):
    """Raised when planner output fails deterministic schema validation."""


class PlannerService:
    """Invoke the LLM and validate planner output against the Phase 2 contract."""

    MAX_SCHEMA_RETRIES = 1

    def __init__(self, llm_service: "LLMService | None" = None) -> None:
        if llm_service is None:
            from services.llm_service import LLMService

            llm_service = LLMService()

        self.llm_service = llm_service
        self.logger = get_logger(self.__class__.__name__)

    def generate(self, prompt: str) -> PlannerOutput:
        last_error: ValueError | None = None

        for attempt in range(self.MAX_SCHEMA_RETRIES + 1):
            try:
                raw_output = self.llm_service.generate_sprint_plan(
                    prompt,
                    PLANNER_OUTPUT_JSON_SCHEMA,
                )
                return self.validate_output(raw_output)
            except (PlannerSchemaError, ValueError) as exc:
                last_error = exc
                self.logger.warning(
                    "Planner output validation failed on attempt %s: %s",
                    attempt + 1,
                    exc,
                )

        message = "Planner output failed schema validation after retry"
        self.logger.error("%s: %s", message, last_error)
        raise PlannerSchemaError(message) from last_error

    def validate_output(self, raw_output: Any) -> PlannerOutput:
        payload = self._parse_json_object(raw_output)
        self._validate_root(payload)
        self._validate_epics(payload["epics"])
        self._validate_sprints(payload["sprints"])
        self._validate_tasks(payload["tasks"], payload["epics"], payload["sprints"])
        return PlannerOutput.from_dict(payload)

    def _parse_json_object(self, raw_output: Any) -> Dict[str, Any]:
        if isinstance(raw_output, str):
            try:
                raw_output = json.loads(raw_output)
            except json.JSONDecodeError as exc:
                raise PlannerSchemaError("Planner output must be valid JSON") from exc

        if not isinstance(raw_output, dict):
            raise PlannerSchemaError("Planner output must be a JSON object")

        return raw_output

    def _validate_root(self, payload: Dict[str, Any]) -> None:
        required = {"epics", "tasks", "sprints"}
        self._reject_extra_fields("planner output", payload, required)

        for field_name in required:
            if field_name not in payload:
                raise PlannerSchemaError(f"Planner output missing '{field_name}'")
            if not isinstance(payload[field_name], list):
                raise PlannerSchemaError(f"Planner output '{field_name}' must be a list")

    def _validate_epics(self, epics: list[Any]) -> None:
        allowed = {"id", "title", "description"}
        seen_ids: set[str] = set()

        for index, epic in enumerate(epics, start=1):
            self._validate_object(f"epic {index}", epic, allowed)
            epic_id = self._require_non_empty_string(f"epic {index} id", epic["id"])
            self._require_non_empty_string(f"epic {index} title", epic["title"])
            self._require_string(f"epic {index} description", epic["description"])
            self._reject_duplicate_id("epic", epic_id, seen_ids)

    def _validate_sprints(self, sprints: list[Any]) -> None:
        allowed = {"id", "title", "goal", "start_date", "end_date"}
        seen_ids: set[str] = set()

        for index, sprint in enumerate(sprints, start=1):
            self._validate_object(f"sprint {index}", sprint, allowed)
            sprint_id = self._require_non_empty_string(f"sprint {index} id", sprint["id"])
            self._require_non_empty_string(f"sprint {index} title", sprint["title"])
            self._require_string(f"sprint {index} goal", sprint["goal"])
            self._require_string(f"sprint {index} start_date", sprint["start_date"])
            self._require_string(f"sprint {index} end_date", sprint["end_date"])
            self._reject_duplicate_id("sprint", sprint_id, seen_ids)

    def _validate_tasks(
        self,
        tasks: list[Any],
        epics: list[Dict[str, Any]],
        sprints: list[Dict[str, Any]],
    ) -> None:
        allowed = {
            "id",
            "epic_id",
            "title",
            "description",
            "priority",
            "dependencies",
            "story_points",
            "sprint_id",
        }
        epic_ids = {epic["id"] for epic in epics}
        sprint_ids = {sprint["id"] for sprint in sprints}
        task_ids: set[str] = set()

        for index, task in enumerate(tasks, start=1):
            self._validate_object(f"task {index}", task, allowed)
            task_id = self._require_non_empty_string(f"task {index} id", task["id"])
            self._reject_duplicate_id("task", task_id, task_ids)
            self._require_non_empty_string(f"task {index} title", task["title"])
            self._require_string(f"task {index} description", task["description"])

            if task["epic_id"] not in epic_ids:
                raise PlannerSchemaError(f"task {index} references unknown epic_id")
            if task["sprint_id"] not in sprint_ids:
                raise PlannerSchemaError(f"task {index} references unknown sprint_id")
            if task["priority"] not in PRIORITY_VALUES:
                raise PlannerSchemaError(f"task {index} priority is invalid")
            if not isinstance(task["story_points"], int) or task["story_points"] <= 0:
                raise PlannerSchemaError(f"task {index} story_points must be a positive integer")
            if not isinstance(task["dependencies"], list):
                raise PlannerSchemaError(f"task {index} dependencies must be a list")
            for dependency in task["dependencies"]:
                if not isinstance(dependency, str):
                    raise PlannerSchemaError(f"task {index} dependencies must contain task IDs")

        for index, task in enumerate(tasks, start=1):
            for dependency in task["dependencies"]:
                if dependency not in task_ids:
                    raise PlannerSchemaError(f"task {index} references unknown dependency")

    def _validate_object(self, label: str, payload: Any, allowed_fields: set[str]) -> None:
        if not isinstance(payload, dict):
            raise PlannerSchemaError(f"{label} must be an object")
        self._reject_extra_fields(label, payload, allowed_fields)
        for field_name in allowed_fields:
            if field_name not in payload:
                raise PlannerSchemaError(f"{label} missing '{field_name}'")

    def _reject_extra_fields(self, label: str, payload: Dict[str, Any], allowed_fields: set[str]) -> None:
        extra_fields = set(payload) - allowed_fields
        if extra_fields:
            raise PlannerSchemaError(f"{label} contains unsupported fields: {sorted(extra_fields)}")

    def _require_non_empty_string(self, label: str, value: Any) -> str:
        value = self._require_string(label, value)
        if not value.strip():
            raise PlannerSchemaError(f"{label} must not be empty")
        return value

    def _require_string(self, label: str, value: Any) -> str:
        if not isinstance(value, str):
            raise PlannerSchemaError(f"{label} must be a string")
        return value

    def _reject_duplicate_id(self, label: str, value: str, seen_ids: set[str]) -> None:
        if value in seen_ids:
            raise PlannerSchemaError(f"Duplicate {label} id '{value}'")
        seen_ids.add(value)


__all__ = ["PlannerSchemaError", "PlannerService"]
