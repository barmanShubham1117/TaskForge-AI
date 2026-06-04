from __future__ import annotations

from typing import Any

__all__ = ["EmployeeExtractionService", "EmployeeService", "generate_employee_id"]


def __getattr__(name: str) -> Any:
    if name == "EmployeeService":
        from .employee_service import EmployeeService

        return EmployeeService

    if name == "EmployeeExtractionService":
        from .extraction_service import EmployeeExtractionService

        return EmployeeExtractionService

    if name == "generate_employee_id":
        from .id_generator import generate_employee_id

        return generate_employee_id

    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
