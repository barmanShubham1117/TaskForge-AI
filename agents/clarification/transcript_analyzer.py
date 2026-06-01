from __future__ import annotations

from typing import Any

from models.workspace.clarification import TranscriptAnalysis
from utils.logger import get_logger


logger = get_logger(__name__)


ANALYSIS_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "timeline": {"type": "boolean"},
        "tech_stack": {"type": "boolean"},
        "priorities": {"type": "boolean"},
        "scope": {"type": "boolean"},
    },
    "required": ["timeline", "tech_stack", "priorities", "scope"],
    "additionalProperties": False,
}


def _empty_analysis() -> TranscriptAnalysis:
    return TranscriptAnalysis(
        timeline=False,
        tech_stack=False,
        priorities=False,
        scope=False,
    )


def _build_prompt(transcript: str) -> str:
    return f"""
Analyze the meeting transcript for planning readiness.

Return exactly one JSON object with these boolean fields:
{{
  "timeline": true | false,
  "tech_stack": true | false,
  "priorities": true | false,
  "scope": true | false
}}

Set each field to true only when sufficient information is present in the
transcript. Set it to false when the information is absent or ambiguous.

Field meanings:
- timeline: delivery dates, sprint duration, deadlines
- tech_stack: languages, frameworks, platforms
- priorities: feature priority, MVP scope, must-haves
- scope: what is in/out of scope, team size, constraints

Transcript:
{transcript}
""".strip()


def _require_bool(payload: dict[str, Any], field: str) -> bool:
    value = payload.get(field)
    if not isinstance(value, bool):
        raise ValueError(f"Transcript analysis field {field} was not a boolean")
    return value


def analyze(transcript: str) -> TranscriptAnalysis:
    logger.info("Starting clarification transcript analysis.")

    try:
        from services.llm_service import LLMService

        response = LLMService().generate_sprint_plan(
            prompt=_build_prompt(transcript),
            schema=ANALYSIS_SCHEMA,
        )

        if not isinstance(response, dict):
            raise ValueError("Transcript analysis response was not a JSON object")

        analysis = TranscriptAnalysis(
            timeline=_require_bool(response, "timeline"),
            tech_stack=_require_bool(response, "tech_stack"),
            priorities=_require_bool(response, "priorities"),
            scope=_require_bool(response, "scope"),
        )
        logger.info(
            "Clarification transcript analysis completed: timeline=%s tech_stack=%s priorities=%s scope=%s",
            analysis.timeline,
            analysis.tech_stack,
            analysis.priorities,
            analysis.scope,
        )
        return analysis
    except Exception:
        logger.warning(
            "Clarification transcript analysis failed; returning empty analysis.",
            exc_info=True,
        )
        return _empty_analysis()
