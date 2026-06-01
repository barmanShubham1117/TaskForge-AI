from __future__ import annotations

from models.workspace.clarification import ClarificationArtifact
from utils.logger import get_logger

from .gap_detector import detect_gaps
from .question_selector import select_questions
from .transcript_analyzer import analyze


logger = get_logger(__name__)


def generate(transcript: str) -> ClarificationArtifact:
    logger.info("Generating clarification artifact.")

    try:
        analysis = analyze(transcript)
        missing_fields = detect_gaps(analysis)
        questions = select_questions(missing_fields)
        artifact = ClarificationArtifact(
            missing_fields=missing_fields,
            questions=questions,
            has_gaps=bool(missing_fields),
        )
        logger.info(
            "Clarification artifact generated: has_gaps=%s missing_fields=%d questions=%d",
            artifact.has_gaps,
            len(artifact.missing_fields),
            len(artifact.questions),
        )
        return artifact
    except Exception:
        logger.warning(
            "Clarification artifact generation failed; returning empty artifact.",
            exc_info=True,
        )
        return ClarificationArtifact()
