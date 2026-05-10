from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List

EMPLOYEE_JSON_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "properties": {
        "id": {"type": "string"},
        "name": {"type": "string"},
        "email": {"type": "string"},
        "role": {"type": "string"},
        "skills": {
            "type": "array",
            "items": {"type": "string"}
        },
        "experience": {"type": "integer"},
        "availability": {"type": "string"},
        "additional_info": {"type": "string"},
    },
    "required": ["id", "name", "role", "skills", "experience", "availability"],
    "additionalProperties": False
}


@dataclass
class Employee:
    id: str
    name: str
    email: str
    role: str
    skills: List[str]
    experience: int
    availability: str
    additional_info: str = ""

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Employee":
        return cls(
            id=str(data.get("id", "")).strip(),
            name=str(data.get("name", "")).strip(),
            email=str(data.get("email", "")).strip(),
            role=str(data.get("role", "")).strip(),
            skills=[str(item).strip() for item in data.get("skills", [])],
            experience=int(data.get("experience", 0)),
            availability=str(data.get("availability", "")).strip(),
            additional_info=str(data.get("additional_info", "")).strip(),
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "role": self.role,
            "skills": self.skills,
            "experience": self.experience,
            "availability": self.availability,
            "additional_info": self.additional_info,
        }


def _validate_string_list(name: str, values: Any) -> None:
    if not isinstance(values, list):
        raise ValueError(f"{name} must be a list of strings")
    for item in values:
        if not isinstance(item, str):
            raise ValueError(f"{name} entries must be strings")


def validate_employee(data: Dict[str, Any]) -> Employee:
    if not isinstance(data, dict):
        raise ValueError("Employee data must be a JSON object")

    required_fields = ["id", "name", "email", "role", "skills", "experience", "availability"]
    for field in required_fields:
        if field not in data:
            raise ValueError(f"Employee data missing required field '{field}'")

    # Validate id
    if not isinstance(data["id"], str) or not data["id"].strip():
        raise ValueError("Employee 'id' must be a non-empty string")

    # Validate name
    if not isinstance(data["name"], str) or not data["name"].strip():
        raise ValueError("Employee 'name' must be a non-empty string")
    
    # Validate email
    if not isinstance(data["email"], str) or not data["email"].strip():
        raise ValueError("Employee 'email' must be a non-empty string")

    # Validate role
    if not isinstance(data["role"], str) or not data["role"].strip():
        raise ValueError("Employee 'role' must be a non-empty string")

    # Validate skills
    _validate_string_list("Employee skills", data["skills"])
    if not data["skills"]:
        raise ValueError("Employee 'skills' must be a non-empty list of strings")

    # Validate experience
    if not isinstance(data["experience"], int) or data["experience"] < 0 or data["experience"] > 50:
        raise ValueError("Employee 'experience' must be an integer between 0 and 50")

    # Validate availability
    if not isinstance(data["availability"], str) or data["availability"] not in ["High", "Medium", "Low"]:
        raise ValueError("Employee 'availability' must be one of: 'High', 'Medium', 'Low'")

    # Validate additional_info
    if "additional_info" in data and not isinstance(data["additional_info"], str):
        raise ValueError("Employee 'additional_info' must be a string")

    return Employee.from_dict(data)