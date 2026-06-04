from __future__ import annotations

from models.employee.employee import AvailabilityLevel, EmployeeRecord

from pydantic import BaseModel, ConfigDict, Field, field_validator


class EmployeeExtractRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    transcript: str = Field(min_length=1)
    existing_employee: EmployeeRecord | None = None

    @field_validator("transcript")
    @classmethod
    def strip_transcript(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Transcript must not be empty")
        return stripped


class EmployeeExtractResult(BaseModel):
    model_config = ConfigDict(extra="ignore")

    name: str | None = None
    designation: str | None = None
    experience_years: int | None = Field(default=None, ge=0, le=50)
    availability: AvailabilityLevel | None = None
    skills: list[str] = Field(default_factory=list)
    additional_info: str = ""

    @field_validator("name", "designation", mode="before")
    @classmethod
    def empty_text_to_none(cls, value: object) -> object:
        if value is None:
            return None
        if isinstance(value, str):
            stripped = value.strip()
            return stripped or None
        return value

    @field_validator("availability", mode="before")
    @classmethod
    def normalize_availability(cls, value: object) -> object:
        if value is None:
            return None
        if not isinstance(value, str):
            return value

        normalized = value.strip().title()
        if normalized not in {"High", "Medium", "Low"}:
            return None
        return normalized

    @field_validator("additional_info", mode="before")
    @classmethod
    def normalize_additional_info(cls, value: object) -> str:
        if value is None:
            return ""
        return str(value).strip()

    @field_validator("skills", mode="before")
    @classmethod
    def normalize_skills(cls, value: object) -> list[str]:
        if not isinstance(value, list):
            return []

        skills = []
        seen = set()
        for item in value:
            skill = str(item).strip()
            key = skill.lower()
            if skill and key not in seen:
                skills.append(skill)
                seen.add(key)
        return skills
