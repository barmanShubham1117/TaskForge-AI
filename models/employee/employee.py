from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


AvailabilityLevel = Literal["High", "Medium", "Low"]


class EmployeeRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    designation: str = Field(min_length=1)
    experience_years: int = Field(ge=0, le=50)
    availability: AvailabilityLevel
    skills: list[str] = Field(min_length=1)
    additional_info: str = ""

    @field_validator("id", "name", "designation")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Field must not be empty")
        return stripped

    @field_validator("availability", mode="before")
    @classmethod
    def normalize_availability(cls, value: object) -> object:
        if not isinstance(value, str):
            return value

        normalized = value.strip().title()
        if normalized not in {"High", "Medium", "Low"}:
            raise ValueError("Availability must be High, Medium, or Low")
        return normalized

    @field_validator("additional_info", mode="before")
    @classmethod
    def normalize_additional_info(cls, value: object) -> str:
        if value is None:
            return ""
        return str(value).strip()

    @field_validator("skills")
    @classmethod
    def normalize_skills(cls, value: list[str]) -> list[str]:
        skills = []
        seen = set()
        for item in value:
            skill = str(item).strip()
            key = skill.lower()
            if skill and key not in seen:
                skills.append(skill)
                seen.add(key)

        if not skills:
            raise ValueError("At least one skill is required")
        return skills
