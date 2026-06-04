from __future__ import annotations

from typing import List

from models.workspace.clarification import TranscriptAnalysis
from utils.logger import get_logger


logger = get_logger(__name__)

REQUIRED_FIELDS: List[str] = ["timeline", "tech_stack", "priorities", "scope"]


def detect_gaps(analysis: TranscriptAnalysis) -> List[str]:
    missing_fields = [
        field
        for field in REQUIRED_FIELDS
        if not getattr(analysis, field)
    ]

    logger.info("Detected %d clarification gaps: %s", len(missing_fields), missing_fields)
    return missing_fields
