from __future__ import annotations

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from app.orchestration.planner_pipeline import (
    PipelineError,
    PipelineStageError,
    PlannerPipelineOrchestrator,
)
from models.api.api_models import (
    GeneratePlanRequest,
    GeneratePlanResponse,
    GetWorkspaceResponse,
    ListWorkspacesResponse,
)
from services.llm_service import LLMService
from services.workspace.repository import WorkspacePersistenceError
from services.workspace.retrieval_service import WorkspaceRetrievalService
from services.workspace.sqlite_repository import SqliteWorkspaceRepository
from services.workspace.storage_service import WorkspaceStorageService
from utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter()


@router.post("/generate-plan", response_model=GeneratePlanResponse)
async def generate_plan(request: GeneratePlanRequest):
    storage = SqliteWorkspaceRepository()
    orchestrator = PlannerPipelineOrchestrator(
        llm_service=LLMService(),
        storage_service=WorkspaceStorageService(repository=storage),
    )

    try:
        workspace = orchestrator.run(request.transcript)
    except PipelineStageError as error:
        logger.warning(
            "Pipeline stage error returned to client - stage=%s code=%s",
            error.stage,
            error.code,
        )
        return _pipeline_error_response(error)
    except PipelineError as error:
        logger.warning(
            "Pipeline error returned to client - stage=%s code=%s",
            error.stage,
            error.code,
        )
        return _pipeline_error_response(error)
    except Exception as error:  # noqa: BLE001
        logger.error("Unexpected route error during plan generation: %s", error, exc_info=True)
        return JSONResponse(
            status_code=500,
            content={
                "error": "PipelineError",
                "message": "Unexpected planner pipeline failure.",
                "code": "PIPELINE_UNEXPECTED_ERROR",
            },
        )

    return GeneratePlanResponse(workspace=workspace)


@router.get("/workspace/{workspace_id}", response_model=GetWorkspaceResponse)
async def get_workspace(workspace_id: str) -> GetWorkspaceResponse | JSONResponse:
    retrieval = WorkspaceRetrievalService(repository=SqliteWorkspaceRepository())
    try:
        workspace = retrieval.get_workspace(workspace_id)
    except WorkspacePersistenceError as error:
        logger.error(
            "Workspace record corrupted - workspace_id=%s error=%s",
            workspace_id,
            error,
            exc_info=True,
        )
        return JSONResponse(
            status_code=500,
            content={
                "error": "WorkspaceCorrupted",
                "message": "Workspace record exists but could not be loaded.",
                "code": "WORKSPACE_CORRUPTED",
            },
        )
    if workspace is None:
        raise HTTPException(status_code=404, detail="Workspace not found")
    return GetWorkspaceResponse(workspace=workspace)


@router.get("/workspaces", response_model=ListWorkspacesResponse)
async def list_workspaces() -> ListWorkspacesResponse | JSONResponse:
    retrieval = WorkspaceRetrievalService(repository=SqliteWorkspaceRepository())
    try:
        workspaces = retrieval.list_workspaces()
    except WorkspacePersistenceError as error:
        logger.error(
            "Workspace summaries could not be loaded: %s",
            error,
            exc_info=True,
        )
        return JSONResponse(
            status_code=500,
            content={
                "error": "WorkspaceListFailed",
                "message": "Workspace summaries could not be loaded.",
                "code": "WORKSPACE_LIST_FAILED",
            },
        )
    return ListWorkspacesResponse(workspaces=workspaces, total=len(workspaces))


def _pipeline_error_response(error: PipelineError) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={
            "error": error.__class__.__name__,
            "message": error.detail,
            "code": error.code,
        },
    )
