from __future__ import annotations

from typing import Any


def generate_employee_id(repository: Any | None = None) -> str:
    if repository is None:
        from repositories.employees import ChromaEmployeeRepository

        repository = ChromaEmployeeRepository()

    return repository.next_id()
