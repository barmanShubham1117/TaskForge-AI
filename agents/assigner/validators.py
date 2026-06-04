from __future__ import annotations

from typing import Any, Dict, List


class AssignmentValidationError(ValueError):
    """Raised when assignment LLM output fails deterministic validation."""


class AssignmentValidator:
    @staticmethod
    def validate_selected_employee(
        response: Dict[str, Any],
        valid_employee_ids: List[str],
    ) -> str:
        if not isinstance(response, dict):
            raise AssignmentValidationError("Response is not a JSON object")

        allowed_fields = {"selected_employee_id"}
        extra_fields = set(response) - allowed_fields
        if extra_fields:
            raise AssignmentValidationError(
                "Response contains unsupported fields: " + str(sorted(extra_fields))
            )

        selected_id = response.get("selected_employee_id")
        if not isinstance(selected_id, str):
            raise AssignmentValidationError("Missing selected_employee_id in response")

        selected_id = selected_id.strip()
        if not selected_id:
            raise AssignmentValidationError("Missing selected_employee_id in response")
        if selected_id not in valid_employee_ids:
            raise AssignmentValidationError(f"Invalid employee_id: {selected_id}")
        return selected_id

    @staticmethod
    def validate_reasoning_summary(response: Dict[str, Any]) -> str:
        if not isinstance(response, dict):
            raise AssignmentValidationError("Response is not a JSON object")

        allowed_fields = {"reasoning_summary"}
        extra_fields = set(response) - allowed_fields
        if extra_fields:
            raise AssignmentValidationError(
                "Response contains unsupported fields: " + str(sorted(extra_fields))
            )

        summary = response.get("reasoning_summary")
        if not isinstance(summary, str):
            raise AssignmentValidationError("Missing reasoning_summary in response")

        summary = summary.strip()
        if not summary:
            raise AssignmentValidationError("Missing reasoning_summary in response")
        if len(summary) > 150:
            raise AssignmentValidationError("Reasoning summary exceeds 150 characters")
        return summary


__all__ = [
    "AssignmentValidationError",
    "AssignmentValidator",
]
