from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.orchestration.repair_pipeline import RepairPipeline
from models.repair import (
    ApplyRepairRequest,
    ApplyRepairResponse,
    ListRepairCandidatesResponse,
)
from services.db_service import DBService
from services.repair.assignment_repair import AssignmentRepairService
from services.repair.repair_engine import RepairEngine
from services.workspace.retrieval_service import WorkspaceRetrievalService
from services.workspace.sqlite_repository import SqliteWorkspaceRepository
from services.workspace.storage_service import WorkspaceStorageService
from utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter()


@router.get(
    "/workspace/{workspace_id}/repairs",
    response_model=ListRepairCandidatesResponse,
)
async def list_repair_candidates(workspace_id: str) -> ListRepairCandidatesResponse | JSONResponse:
    pipeline = _build_pipeline()
    response = pipeline.list_candidates(workspace_id)
    if not response.success and response.errors:
        return JSONResponse(status_code=404, content=response.model_dump(mode="json"))
    return response


@router.post(
    "/workspace/{workspace_id}/repair",
    response_model=ApplyRepairResponse,
)
async def apply_repair(
    workspace_id: str,
    request: ApplyRepairRequest,
) -> ApplyRepairResponse | JSONResponse:
    pipeline = _build_pipeline()
    try:
        response = pipeline.apply_repair(workspace_id, request)
    except Exception as error:  # noqa: BLE001
        logger.error("Unexpected repair route failure: %s", error, exc_info=True)
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "workspace": None,
                "repair_action": None,
                "warnings": [],
                "errors": [
                    {
                        "code": "REPAIR_UNEXPECTED_ERROR",
                        "message": "Unexpected repair workflow failure.",
                    }
                ],
                "metadata": {"repair_status": "failed"},
            },
        )

    if not response.success:
        status_code = 404 if _has_error(response, "WORKSPACE_NOT_FOUND") else 422
        return JSONResponse(status_code=status_code, content=response.model_dump(mode="json"))
    return response


def _build_pipeline() -> RepairPipeline:
    repository = SqliteWorkspaceRepository()
    return RepairPipeline(
        retrieval_service=WorkspaceRetrievalService(repository=repository),
        storage_service=WorkspaceStorageService(repository=repository),
        repair_engine=RepairEngine(
            assignment_repair=AssignmentRepairService(
                employee_provider=lambda: DBService().get_all_documents("employees")
            )
        ),
    )


def _has_error(response: ApplyRepairResponse, code: str) -> bool:
    return any(error.code == code for error in response.errors)
