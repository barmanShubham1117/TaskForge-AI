from __future__ import annotations

from datetime import datetime
import re
from typing import Any

from models.employee import EmployeeRecord
from services.db_service import DBService
from services.embedding_service import EmbeddingService


class ChromaEmployeeRepository:
    collection_name = "employees"

    def __init__(
        self,
        db_service: DBService | None = None,
        embedding_service: EmbeddingService | None = None,
    ) -> None:
        self.db_service = db_service or DBService()
        self.embedding_service = embedding_service or EmbeddingService()

    def list(self) -> list[EmployeeRecord]:
        employees = []
        for document in self.db_service.get_all_documents(self.collection_name):
            try:
                employees.append(self._document_to_record(document))
            except ValueError:
                continue

        return sorted(
            employees,
            key=lambda employee: employee.id,
        )

    def get(self, employee_id: str) -> EmployeeRecord | None:
        return next((employee for employee in self.list() if employee.id == employee_id), None)

    def create(self, employee: EmployeeRecord) -> EmployeeRecord:
        document = self._employee_text(employee)
        self.db_service.add_document(
            self.collection_name,
            employee.id,
            document,
            self.embedding_service.embed(document),
            self._metadata(employee),
        )
        return employee

    def update(self, employee: EmployeeRecord) -> EmployeeRecord:
        document = self._employee_text(employee)
        self.db_service.update_document(
            self.collection_name,
            employee.id,
            document=document,
            embedding=self.embedding_service.embed(document),
            metadata=self._metadata(employee),
        )
        return employee

    def delete(self, employee_id: str) -> None:
        self.db_service.delete_document(self.collection_name, employee_id)

    def next_id(self) -> str:
        highest = 0
        for employee in self.list():
            match = re.fullmatch(r"emp-(\d+)", employee.id)
            if match:
                highest = max(highest, int(match.group(1)))
        return f"emp-{highest + 1:03d}"

    def _document_to_record(self, document: dict[str, Any]) -> EmployeeRecord:
        metadata = document.get("metadata") or {}
        skills = self._parse_skills(metadata.get("skills", ""))
        return EmployeeRecord(
            id=str(document.get("id", "")).strip(),
            name=str(metadata.get("name", "")).strip() or str(document.get("id", "")).strip(),
            designation=str(metadata.get("designation") or metadata.get("role") or "").strip() or "Unspecified",
            experience_years=int(metadata.get("experience_years") or metadata.get("experience") or 0),
            availability=self._normalize_availability(metadata.get("availability"), metadata.get("availability_hours")),
            skills=skills or ["Unspecified"],
            additional_info=str(metadata.get("additional_info") or "").strip(),
        )

    def _metadata(self, employee: EmployeeRecord) -> dict[str, Any]:
        skills = ", ".join(employee.skills)
        return {
            "source": "employee_management_modal",
            "type": "employee",
            "upload_timestamp": datetime.now().isoformat(),
            "name": employee.name,
            "designation": employee.designation,
            "role": employee.designation,
            "experience_years": employee.experience_years,
            "experience": employee.experience_years,
            "availability": employee.availability,
            "skills": skills,
            "additional_info": employee.additional_info,
        }

    def _employee_text(self, employee: EmployeeRecord) -> str:
        skills = ", ".join(employee.skills)
        return (
            f"{employee.name} is a {employee.designation} with "
            f"{employee.experience_years} years of professional experience. "
            f"Core skills include {skills}. Availability is {employee.availability}. "
            f"Additional background: {employee.additional_info or 'N/A'}."
        )

    def _parse_skills(self, value: Any) -> list[str]:
        if isinstance(value, list):
            return [str(skill).strip() for skill in value if str(skill).strip()]
        if isinstance(value, str):
            return [skill.strip() for skill in value.split(",") if skill.strip()]
        return []

    def _normalize_availability(self, value: Any, legacy_hours: Any = None) -> str:
        normalized = str(value or "").strip().title()
        if normalized in {"High", "Medium", "Low"}:
            return normalized

        try:
            hours = int(legacy_hours or 0)
        except (TypeError, ValueError):
            hours = 0

        if hours >= 32:
            return "High"
        if hours >= 16:
            return "Medium"
        return "Low"
