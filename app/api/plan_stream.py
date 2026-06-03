from __future__ import annotations

import asyncio
import threading
from queue import Queue

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from app.orchestration.planner_pipeline import (
    PipelineError,
    PlannerPipelineOrchestrator,
)
from app.streaming.event_encoder import encode_sse_event
from app.streaming.event_publisher import StreamEventPublisher
from models.api.api_models import GeneratePlanRequest
from models.streaming import StreamEvent
from services.llm_service import LLMService
from services.workspace.sqlite_repository import SqliteWorkspaceRepository
from services.workspace.storage_service import WorkspaceStorageService
from utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter()
_DONE = object()


@router.post("/generate-plan/stream")
async def generate_plan_stream(
    request_body: GeneratePlanRequest,
    request: Request,
) -> StreamingResponse:
    event_queue: Queue[StreamEvent | object] = Queue()
    publisher = StreamEventPublisher()

    def event_sink(
        event: str,
        payload: dict,
        workspace_id: str | None = None,
    ) -> StreamEvent:
        stream_event = publisher.emit(
            event=event,
            payload=payload,
            workspace_id=workspace_id,
        )
        event_queue.put(stream_event)
        return stream_event

    def run_pipeline() -> None:
        workspace_id: str | None = None
        try:
            orchestrator = _build_orchestrator()
            orchestrator.run(request_body.transcript, event_sink=event_sink)
        except PipelineError as error:
            workspace_id = _last_workspace_id(event_queue)
            logger.warning(
                "SSE stream failed - workspace_id=%s stage=%s code=%s",
                workspace_id,
                error.stage,
                error.code,
            )
        except Exception as error:  # noqa: BLE001
            workspace_id = _last_workspace_id(event_queue)
            logger.error(
                "Unexpected SSE stream failure - workspace_id=%s error=%s",
                workspace_id,
                error,
                exc_info=True,
            )
            event_sink(
                "workflow.failed",
                {
                    "workspace_id": workspace_id,
                    "stage": "stream",
                    "code": "PIPELINE_UNEXPECTED_ERROR",
                    "message": "Unexpected streaming pipeline failure.",
                },
                workspace_id,
            )
        finally:
            event_queue.put(_DONE)

    async def stream_events():
        worker = threading.Thread(target=run_pipeline, daemon=True)
        worker.start()
        logger.info("SSE stream opened")

        while True:
            if await request.is_disconnected():
                logger.info("SSE client disconnected - workspace_id=%s", _last_workspace_id(event_queue))
                break

            item = await asyncio.to_thread(event_queue.get)
            if item is _DONE:
                logger.info("SSE stream completed - workspace_id=%s", _last_workspace_id(event_queue))
                break
            yield encode_sse_event(item)

    return StreamingResponse(
        stream_events(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )


def _build_orchestrator() -> PlannerPipelineOrchestrator:
    storage = SqliteWorkspaceRepository()
    return PlannerPipelineOrchestrator(
        llm_service=LLMService(),
        storage_service=WorkspaceStorageService(repository=storage),
    )


def _last_workspace_id(event_queue: Queue[StreamEvent | object]) -> str | None:
    for item in reversed(list(event_queue.queue)):
        if isinstance(item, StreamEvent) and item.workspace_id:
            return item.workspace_id
    return None
