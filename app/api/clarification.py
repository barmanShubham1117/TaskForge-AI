from __future__ import annotations

from fastapi import APIRouter

from agents.clarification import run_clarification
from models.api.api_models import ClarificationResponse, GeneratePlanRequest
from utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter()


@router.post("/clarification", response_model=ClarificationResponse)
async def analyze_clarification(request: GeneratePlanRequest) -> ClarificationResponse:
    logger.info("Received clarification preflight request.")
    artifact = run_clarification(request.transcript)

    return ClarificationResponse(
        missing_fields=artifact.missing_fields,
        questions=[
            {"field": question.field, "question": question.question}
            for question in artifact.questions
        ],
        has_gaps=artifact.has_gaps,
    )
