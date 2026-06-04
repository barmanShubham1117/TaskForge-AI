from __future__ import annotations

from typing import Any, Dict, List

from models.retrieval import RetrievalCandidate, RetrievalMetadata, TaskRetrievalResult
from utils.logger import get_logger

logger = get_logger(__name__)


class RetrievalResultFormatter:
    """Format ranked candidates into the public retriever result contract."""

    def format(
        self,
        task_id: str,
        query_used: str,
        ranked_candidates: List[RetrievalCandidate],
        top_k_requested: int,
        filters_applied: Dict[str, Any],
        collection_name: str = "employees",
    ) -> TaskRetrievalResult:
        metadata = RetrievalMetadata(
            top_k_requested=top_k_requested,
            top_k_returned=len(ranked_candidates),
            filters_applied=filters_applied or {},
            collection_name=collection_name,
        )
        logger.debug(
            "Formatted retrieval result for task_id=%s candidates=%s",
            task_id,
            len(ranked_candidates),
        )
        return TaskRetrievalResult(
            task_id=task_id,
            query_used=query_used,
            candidates=ranked_candidates,
            retrieval_metadata=metadata,
        )
