import sys
import os
import time
from contextlib import asynccontextmanager
from typing import Any, Dict, List
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, field_validator
from app.config import settings
from agents.planner_agent import PlannerAgent
from agents.assigner_agent import AssignerAgent
from logger import get_logger
from rag.ingest import IngestionPipeline
from services.db_service import DBService
from services.embedding_service import EmbeddingService
from models.employee_model import validate_employee as validate_employee_model

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Loading embedding model during API startup.")
    EmbeddingService().embed("TaskForge AI embedding model startup warmup")
    logger.info("Embedding model loaded successfully during API startup.")
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=settings.app_description,
    lifespan=lifespan,
)


class AddEmployeeRequest(BaseModel):
    employee: Dict[str, Any]

    @field_validator("employee")
    @classmethod
    def employee_must_be_non_empty(cls, v: Dict[str, Any]) -> Dict[str, Any]:
        if not isinstance(v, dict) or not v:
            raise ValueError("employee must be a non-empty dict")
        return v


class AddEmployeesRequest(BaseModel):
    employees: List[Dict[str, Any]]

    @field_validator("employees")
    @classmethod
    def employees_must_be_non_empty(cls, v: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        if not isinstance(v, list) or not v:
            raise ValueError("employees must be a non-empty list")
        return v


class UpdateEmployeeRequest(BaseModel):
    employee: Dict[str, Any]

    @field_validator("employee")
    @classmethod
    def employee_must_be_non_empty(cls, v: Dict[str, Any]) -> Dict[str, Any]:
        if not isinstance(v, dict) or not v:
            raise ValueError("employee must be a non-empty dict")
        return v


class SprintPlanRequest(BaseModel):
    transcript: str

    @field_validator("transcript")
    @classmethod
    def transcript_must_not_be_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("transcript must not be empty")
        return v.strip()


def _ok(data: Any) -> Dict[str, Any]:
    return {"success": True, "data": data, "error": None}


def _err(message: Any) -> Dict[str, Any]:
    return {"success": False, "data": None, "error": message}


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content=_err(exc.detail))


@app.exception_handler(RequestValidationError)
async def request_validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(status_code=422, content=_err(jsonable_encoder(exc.errors())))


@app.get("/api/health")
def health_check():
    logger.info("Health check requested.")
    return _ok({"status": "ok"})


@app.post("/api/employee")
def add_employee(request: AddEmployeeRequest):
    logger.info("Received POST:/api/employee request.")
    ingestion = IngestionPipeline()
    db = DBService()

    valid, error = ingestion.validate_employee(request.employee)
    if not valid:
        logger.warning("Employee validation failed: %s", error)
        raise HTTPException(status_code=400, detail=error)

    try:
        success = ingestion.ingest_employee(request.employee)
    except Exception as exc:
        logger.error("Unexpected error adding employee.", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error.")

    if not success:
        logger.error("Employee ingestion failed for id=%s", request.employee.get("id"))
        raise HTTPException(status_code=500, detail="Internal server error.")

    logger.info("Employee added successfully: %s", request.employee.get("id"))
    return _ok({"id": request.employee.get("id"), "message": "Employee added successfully"})


@app.post("/api/employees")
def add_employees_bulk(request: AddEmployeesRequest):
    logger.info("Received POST:/api/employees request for %d employees.", len(request.employees))
    ingestion = IngestionPipeline()
    db = DBService()

    valid_records, errors = ingestion.validate_employees(request.employees)
    validation_errors = [error for _, error in errors]
    validation_failed_ids = [
        request.employees[index].get("id", f"index_{index}")
        for index, _ in errors
    ]

    if not valid_records:
        logger.warning("Bulk employee validation failed: all records invalid")
        raise HTTPException(status_code=400, detail=validation_errors)

    try:
        ingestion_result = ingestion.ingest_employees(valid_records)
    except Exception as exc:
        logger.error("Unexpected error during bulk employee ingestion.", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error.")

    result = {
        "total": len(request.employees),
        "successful": ingestion_result.get("successful", 0),
        "failed": len(request.employees) - ingestion_result.get("successful", 0),
        "failed_ids": validation_failed_ids + ingestion_result.get("failed_ids", []),
        "errors": validation_errors + ingestion_result.get("errors", []),
    }

    logger.info(
        "Bulk ingestion completed: total=%d successful=%d failed=%d",
        result.get("total", 0),
        result.get("successful", 0),
        result.get("failed", 0),
    )
    return _ok(result)


@app.get("/api/employees")
def list_employees():
    logger.info("Received GET:/api/employees list request.")
    ingestion = IngestionPipeline()
    db = DBService()

    try:
        employees = db.get_all_documents("employees")
    except Exception as exc:
        logger.error("Failed to retrieve employees.", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error.")

    logger.info("Retrieved %d employees.", len(employees))
    return _ok({"employees": employees, "total": len(employees)})


@app.get("/api/employee/{employee_id}")
def get_employee(employee_id: str):
    logger.info("Received /api/employee/%s request.", employee_id)
    ingestion = IngestionPipeline()
    db = DBService()

    try:
        employees = db.get_all_documents("employees")
    except Exception as exc:
        logger.error("Failed to retrieve employee by id.", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error.")

    match = next((employee for employee in employees if employee.get("id") == employee_id), None)
    if not match:
        logger.warning("Employee not found: %s", employee_id)
        raise HTTPException(status_code=404, detail="Employee not found")

    logger.info("Employee retrieved: %s", employee_id)
    return _ok(match)


@app.put("/api/employee/{employee_id}")
def update_employee(employee_id: str, request: UpdateEmployeeRequest):
    logger.info("Received PUT:/api/employee/%s update request.", employee_id)
    ingestion = IngestionPipeline()
    db = DBService()
    embedder = EmbeddingService()

    valid, error = ingestion.validate_employee(request.employee)
    if not valid:
        logger.warning("Employee validation failed during update: %s", error)
        raise HTTPException(status_code=400, detail=error)

    try:
        validated_employee = validate_employee_model(request.employee)
        text = ingestion._create_employee_text(request.employee)
        embedding = embedder.embed(text)

        metadata = {
            "source": "api_request",
            "type": "employee",
            "upload_timestamp": datetime.now().isoformat(),
            "name": validated_employee.name,
            "email": validated_employee.email,
            "availability": validated_employee.availability,
            "experience": validated_employee.experience,
            "role": validated_employee.role,
            "additional_info": validated_employee.additional_info,
        }

        db.update_document(
            "employees",
            employee_id,
            document=text,
            embedding=embedding,
            metadata=metadata,
        )
    except ValueError as exc:
        logger.warning("Employee update not found: %s", employee_id)
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        logger.error("Failed to update employee.", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error.")

    logger.info("Employee updated successfully: %s", employee_id)
    return _ok({"id": employee_id, "message": "Employee updated successfully"})


@app.delete("/api/employee/{employee_id}")
def delete_employee(employee_id: str):
    logger.info("Received DELETE:/api/employee/%s delete request.", employee_id)
    ingestion = IngestionPipeline()
    db = DBService()

    try:
        employees = db.get_all_documents("employees")
    except Exception as exc:
        logger.error("Failed to retrieve employees for delete.", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error.")

    if not any(employee.get("id") == employee_id for employee in employees):
        logger.warning("Employee not found for deletion: %s", employee_id)
        raise HTTPException(status_code=404, detail="Employee not found")

    try:
        db.delete_document("employees", employee_id)
    except Exception as exc:
        logger.error("Failed to delete employee.", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error.")

    logger.info("Employee deleted successfully: %s", employee_id)
    return _ok({"id": employee_id, "message": "Employee deleted successfully"})


@app.post("/api/plan-sprint")
def plan_sprint(request: SprintPlanRequest):
    logger.info("Received POST:/api/plan-sprint request.")
    db = DBService()

    try:
        employees = db.get_all_documents("employees")
    except Exception as exc:
        logger.error("Failed to verify employee data before sprint planning.", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error.")

    if not employees:
        logger.warning("No employee data found before sprint planning.")
        raise HTTPException(
            status_code=400,
            detail="No employee data found. Please add employees before running the sprint planner."
        )

    start_time = time.time()
    planner = PlannerAgent()
    try:
        plan_result = planner.plan_from_transcript(request.transcript)
    except ValueError as exc:
        logger.warning(str(exc))
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        logger.error("Unexpected error during sprint planning.", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error.")

    assigner = AssignerAgent()
    try:
        assigned_result = assigner.assign_sprint_plan(plan_result["plan"])
    except Exception as exc:
        logger.error("Unexpected error during sprint assignment.", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error.")

    elapsed = time.time() - start_time
    logger.info("Sprint plan generated and assigned successfully in %.2fs", elapsed)
    return _ok({"plan": assigned_result["plan"], "total_elapsed_seconds": elapsed})
