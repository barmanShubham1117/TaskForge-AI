from __future__ import annotations

from typing import List

from models.workspace.clarification import ClarificationQuestion
from utils.logger import get_logger


logger = get_logger(__name__)

QUESTION_TEMPLATES: dict[str, str] = {
    "timeline": "What is the expected delivery timeline or sprint duration for this project?",
    "tech_stack": "Which technology stack or frameworks should be used for this project?",
    "priorities": "Which features or deliverables are the highest priority for this sprint?",
    "scope": "What is in scope for this sprint, and are there any known constraints?",
}


def select_questions(missing_fields: List[str]) -> List[ClarificationQuestion]:
    questions = [
        ClarificationQuestion(field=field, question=QUESTION_TEMPLATES[field])
        for field in missing_fields[:3]
        if field in QUESTION_TEMPLATES
    ]

    logger.info("Selected %d clarification questions.", len(questions))
    return questions
