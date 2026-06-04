from __future__ import annotations

from typing import Any

from models.employee import EmployeeExtractResult
from services.llm_service import LLMService


EMPLOYEE_EXTRACT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "name": {"type": ["string", "null"]},
        "designation": {"type": ["string", "null"]},
        "experience_years": {"type": ["integer", "null"], "minimum": 0, "maximum": 50},
        "availability": {"type": ["string", "null"], "enum": ["High", "Medium", "Low", None]},
        "skills": {"type": "array", "items": {"type": "string"}},
        "additional_info": {"type": "string"},
    },
    "required": ["name", "designation", "experience_years", "availability", "skills", "additional_info"],
    "additionalProperties": False,
}


class EmployeeExtractionService:
    def __init__(self, llm_service: LLMService | None = None) -> None:
        self.llm_service = llm_service or LLMService()

    def extract(self, transcript: str, existing_employee: dict[str, Any] | None = None) -> EmployeeExtractResult:
        existing_context = (
            f"Existing employee JSON:\n{existing_employee}\n\n"
            if existing_employee
            else "Existing employee JSON: null\n\n"
        )
        prompt = (
            "Update or create an employee profile from the transcript. "
            "If existing employee data is provided, use it as the baseline and apply the transcript as add/remove/update instructions. "
            "First populate the main fields: name, designation, experience_years, availability, and skills. "
            "Then create additional_info as one concise professional background sentence derived from the transcript and existing data. "
            "Availability must be one of High, Medium, Low, or null. "
            "Return valid JSON matching the provided schema. Never invent unavailable values; "
            "use null for missing scalar fields, [] for missing skills, and an empty string for missing additional_info.\n\n"
            f"{existing_context}"
            f"Transcript:\n{transcript}"
        )
        raw = self.llm_service.generate_structured_json(
            prompt=prompt,
            schema=EMPLOYEE_EXTRACT_SCHEMA,
            schema_name="employee_extract",
            system_message="You extract employee profile data into strict JSON.",
        )
        return EmployeeExtractResult.model_validate(raw)
