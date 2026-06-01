from __future__ import annotations

import re
from typing import List

from models.sprint_model import TaskPlan
from utils.logger import get_logger

logger = get_logger(__name__)


class TaskQueryBuilder:
    """Build deterministic employee retrieval queries from planner tasks."""

    def build_query(self, task: TaskPlan) -> str:
        fields = [task.title, task.description, task.epic_id]
        parts = [str(value).strip() for value in fields if str(value).strip()]
        query = " ".join(parts)

        if not query:
            logger.warning("Cannot build retrieval query for empty task fields: task_id=%s", task.id)
            raise ValueError("Cannot build query from empty task fields")

        logger.debug("Built retrieval query for task_id=%s", task.id)
        return query

    def extract_skill_terms(self, task: TaskPlan) -> List[str]:
        fields = [task.title, task.description, task.epic_id]
        query = " ".join(str(value).strip() for value in fields if str(value).strip())
        if not query:
            return []

        tokens = re.split(r"[\s\W_]+", query.lower())
        return [token for token in tokens if token]
