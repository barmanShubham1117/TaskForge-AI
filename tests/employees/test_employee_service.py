from __future__ import annotations

from models.employee import EmployeeCreate, EmployeeRecord, EmployeeUpdate
from services.employees.employee_service import EmployeeService


class FakeEmployeeRepository:
    def __init__(self) -> None:
        self.employee = EmployeeRecord(
            id="emp-001",
            name="Tanvi Rao",
            designation="Backend Engineer",
            experience_years=5,
            availability="High",
            skills=["FastAPI"],
            additional_info="Tanvi owns enterprise-grade backend services.",
        )

    def list(self) -> list[EmployeeRecord]:
        return [self.employee]

    def get(self, employee_id: str) -> EmployeeRecord | None:
        if employee_id == self.employee.id:
            return self.employee
        return None

    def create(self, employee: EmployeeRecord) -> EmployeeRecord:
        self.employee = employee
        return employee

    def update(self, employee: EmployeeRecord) -> EmployeeRecord:
        self.employee = employee
        return employee

    def delete(self, employee_id: str) -> None:
        return None

    def next_id(self) -> str:
        return "emp-002"


def test_form_update_preserves_existing_additional_info() -> None:
    service = EmployeeService(repository=FakeEmployeeRepository())

    updated = service.update_employee(
        "emp-001",
        EmployeeUpdate(
            name="Tanvi Rao",
            designation="AI Engineer",
            experience_years=6,
            availability="Medium",
            skills=["FastAPI", "RAG"],
        ),
    )

    assert updated.designation == "AI Engineer"
    assert updated.additional_info == "Tanvi owns enterprise-grade backend services."


def test_voice_enriched_update_replaces_additional_info() -> None:
    service = EmployeeService(repository=FakeEmployeeRepository())

    updated = service.update_employee(
        "emp-001",
        EmployeeUpdate(
            name="Tanvi Rao",
            designation="AI Engineer",
            experience_years=6,
            availability="Medium",
            skills=["FastAPI", "RAG"],
            additional_info="Tanvi has strong expertise in building and maintaining enterprise-grade applications.",
        ),
    )

    assert updated.additional_info == (
        "Tanvi has strong expertise in building and maintaining enterprise-grade applications."
    )


def test_form_create_defaults_additional_info_to_empty() -> None:
    repository = FakeEmployeeRepository()
    service = EmployeeService(repository=repository)

    created = service.create_employee(
        EmployeeCreate(
            name="Rahul Sharma",
            designation="Senior Backend Engineer",
            experience_years=6,
            availability="High",
            skills=["Node.js", "FastAPI"],
        )
    )

    assert created.id == "emp-002"
    assert created.additional_info == ""
