from __future__ import annotations

from typing import Any

from models.employee import EmployeeCreate, EmployeeRecord, EmployeeUpdate
from services.employees.id_generator import generate_employee_id


class EmployeeNotFoundError(ValueError):
    pass


class EmployeeService:
    def __init__(self, repository: Any | None = None) -> None:
        if repository is None:
            from repositories.employees import ChromaEmployeeRepository

            repository = ChromaEmployeeRepository()

        self.repository = repository

    def list_employees(self) -> list[EmployeeRecord]:
        return self.repository.list()

    def get_employee(self, employee_id: str) -> EmployeeRecord:
        employee = self.repository.get(employee_id)
        if employee is None:
            raise EmployeeNotFoundError("Employee not found")
        return employee

    def create_employee(self, request: EmployeeCreate) -> EmployeeRecord:
        data = request.model_dump()
        data["additional_info"] = data.get("additional_info") or ""
        employee = EmployeeRecord(id=generate_employee_id(self.repository), **data)
        return self.repository.create(employee)

    def update_employee(self, employee_id: str, request: EmployeeUpdate) -> EmployeeRecord:
        existing_employee = self.get_employee(employee_id)
        data = request.model_dump()
        data["additional_info"] = (
            data.get("additional_info")
            if data.get("additional_info") is not None
            else existing_employee.additional_info
        )
        employee = EmployeeRecord(id=employee_id, **data)
        return self.repository.update(employee)

    def delete_employee(self, employee_id: str) -> None:
        self.get_employee(employee_id)
        self.repository.delete(employee_id)
