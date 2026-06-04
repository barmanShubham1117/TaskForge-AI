from __future__ import annotations

import asyncio
import threading
from queue import Queue

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, StreamingResponse

from app.orchestration.export_pipeline import ExportPipeline
from app.streaming.event_encoder import encode_sse_event
from app.streaming.event_publisher import StreamEventPublisher
from integrations.trello import TrelloClient
from models.api.export import (
    ExportApiResponse,
    ExportHistoryApiResponse,
    ExportValidationApiResponse,
    TrelloExportRequest,
    TrelloExportValidateRequest,
)
from models.streaming import StreamEvent
from repositories.export import ExportRepositoryRegistry
from repositories.export.trello_repository import TrelloExportRepository
from services.workspace.retrieval_service import WorkspaceRetrievalService
from services.workspace.sqlite_repository import SqliteWorkspaceRepository
from services.workspace.storage_service import WorkspaceStorageService
from utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter()
_DONE = object()


@router.post(
    "/workspace/{workspace_id}/export/trello/validate",
    response_model=ExportValidationApiResponse,
)
async def validate_trello_export(
    workspace_id: str,
    request: TrelloExportValidateRequest,
) -> ExportValidationApiResponse | JSONResponse:
    response = _build_pipeline().validate_trello(workspace_id, request)
    if not response.success:
        status_code = 404 if _has_error(response.errors, "WORKSPACE_NOT_FOUND") else 422
        return JSONResponse(status_code=status_code, content=response.model_dump(mode="json"))
    return response


@router.post(
    "/workspace/{workspace_id}/export/trello",
    response_model=ExportApiResponse,
)
async def export_trello(
    workspace_id: str,
    request: TrelloExportRequest,
) -> ExportApiResponse | JSONResponse:
    response = _build_pipeline().export_trello(workspace_id, request)
    if not response.success:
        status_code = 404 if _has_error(response.errors, "WORKSPACE_NOT_FOUND") else 422
        return JSONResponse(status_code=status_code, content=response.model_dump(mode="json"))
    return response


@router.post("/workspace/{workspace_id}/export/trello/stream")
async def export_trello_stream(
    workspace_id: str,
    request_body: TrelloExportRequest,
    request: Request,
) -> StreamingResponse:
    event_queue: Queue[StreamEvent | object] = Queue()
    publisher = StreamEventPublisher()

    def event_sink(event: str, payload: dict, workspace_id_value: str | None = None) -> StreamEvent:
        stream_event = publisher.emit(
            event=event,
            payload=payload,
            workspace_id=workspace_id_value,
        )
        event_queue.put(stream_event)
        return stream_event

    def run_pipeline() -> None:
        try:
            _build_pipeline().export_trello(workspace_id, request_body, event_sink=event_sink)
        except Exception as error:  # noqa: BLE001
            logger.error("Unexpected export stream failure: %s", error, exc_info=True)
            event_sink(
                "export.failed",
                {
                    "export_id": None,
                    "provider": "trello",
                    "status": "failed",
                    "stage": "stream",
                    "errors": [
                        {
                            "code": "EXPORT_INTERNAL_ERROR",
                            "message": "Unexpected export streaming failure.",
                            "target": {},
                            "recoverable": True,
                        }
                    ],
                },
                workspace_id,
            )
        finally:
            event_queue.put(_DONE)

    async def stream_events():
        worker = threading.Thread(target=run_pipeline, daemon=True)
        worker.start()
        logger.info("Export SSE stream opened - workspace_id=%s", workspace_id)

        while True:
            if await request.is_disconnected():
                logger.info("Export SSE client disconnected - workspace_id=%s", workspace_id)
                break
            item = await asyncio.to_thread(event_queue.get)
            if item is _DONE:
                logger.info("Export SSE stream completed - workspace_id=%s", workspace_id)
                break
            yield encode_sse_event(item)

    return StreamingResponse(
        stream_events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )


@router.get(
    "/workspace/{workspace_id}/exports",
    response_model=ExportHistoryApiResponse,
)
async def list_exports(workspace_id: str) -> ExportHistoryApiResponse | JSONResponse:
    response = _build_pipeline().list_history(workspace_id)
    if not response.success:
        return JSONResponse(status_code=404, content=response.model_dump(mode="json"))
    return response


def _build_pipeline() -> ExportPipeline:
    workspace_repository = SqliteWorkspaceRepository()
    registry = ExportRepositoryRegistry()
    registry.register(TrelloExportRepository(client=TrelloClient()))
    return ExportPipeline(
        retrieval_service=WorkspaceRetrievalService(repository=workspace_repository),
        storage_service=WorkspaceStorageService(repository=workspace_repository),
        repository_registry=registry,
    )


def _has_error(errors: list, code: str) -> bool:
    return any(getattr(error, "code", None) == code for error in errors)
