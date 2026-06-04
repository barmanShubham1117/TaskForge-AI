from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import ValidationError

from models.employee import EmployeeCreate, EmployeeExtractRequest, EmployeeUpdate
from rag.ingest import IngestionPipeline
from services.employees import EmployeeExtractionService, EmployeeService
from services.employees.employee_service import EmployeeNotFoundError
from utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter()


def _ok(data: Any) -> dict[str, Any]:
    return {"success": True, "data": data, "warnings": [], "errors": [], "metadata": {}}


def _validation_error(error: ValidationError) -> HTTPException:
    return HTTPException(status_code=422, detail=[{"loc": item["loc"], "msg": item["msg"]} for item in error.errors()])


def _employee_service() -> EmployeeService:
    return EmployeeService()


@router.get("/employees")
def list_employees() -> dict[str, Any]:
    try:
        employees = [employee.model_dump() for employee in _employee_service().list_employees()]
    except Exception:
        logger.error("Failed to list managed employees.", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to load employees.")

    return _ok({"employees": employees, "total": len(employees)})


@router.post("/employees")
def create_employee(payload: dict[str, Any]) -> dict[str, Any]:
    if "employees" in payload:
        employees = payload.get("employees")
        if not isinstance(employees, list) or not employees:
            raise HTTPException(status_code=422, detail="employees must be a non-empty list")

        ingestion = IngestionPipeline()
        valid_records, errors = ingestion.validate_employees(employees)
        validation_errors = [error for _, error in errors]
        validation_failed_ids = [
            employees[index].get("id", f"index_{index}") if isinstance(employees[index], dict) else f"index_{index}"
            for index, _ in errors
        ]

        if not valid_records:
            raise HTTPException(status_code=400, detail=validation_errors)

        result = ingestion.ingest_employees(valid_records)
        result["failed_ids"] = validation_failed_ids + result.get("failed_ids", [])
        result["errors"] = validation_errors + result.get("errors", [])
        result["failed"] = len(employees) - result.get("successful", 0)
        result["total"] = len(employees)
        return _ok(result)

    employee_payload = payload.get("employee", payload)

    try:
        request = EmployeeCreate.model_validate(employee_payload)
        employee = _employee_service().create_employee(request)
    except ValidationError as error:
        raise _validation_error(error)
    except Exception:
        logger.error("Failed to create managed employee.", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to save employee.")

    return _ok({"employee": employee.model_dump()})


@router.post("/employees/extract")
def extract_employee(request: EmployeeExtractRequest) -> dict[str, Any]:
    try:
        result = EmployeeExtractionService().extract(
            request.transcript,
            request.existing_employee.model_dump() if request.existing_employee else None,
        )
    except Exception:
        logger.error("Failed to extract employee details.", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to extract employee details.")

    return _ok(result.model_dump())


@router.get("/employees/{employee_id}")
def get_employee(employee_id: str) -> dict[str, Any]:
    try:
        employee = _employee_service().get_employee(employee_id)
    except EmployeeNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except Exception:
        logger.error("Failed to get managed employee.", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to load employee.")

    return _ok({"employee": employee.model_dump()})


@router.put("/employees/{employee_id}")
def update_employee(employee_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    employee_payload = payload.get("employee", payload)
    try:
        request = EmployeeUpdate.model_validate(employee_payload)
        employee = _employee_service().update_employee(employee_id, request)
    except ValidationError as error:
        raise _validation_error(error)
    except EmployeeNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except Exception:
        logger.error("Failed to update managed employee.", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to save employee.")

    return _ok({"employee": employee.model_dump()})


@router.delete("/employees/{employee_id}")
def delete_employee(employee_id: str) -> dict[str, Any]:
    try:
        _employee_service().delete_employee(employee_id)
    except EmployeeNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except Exception:
        logger.error("Failed to delete managed employee.", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to delete employee.")

    return _ok({"id": employee_id})
