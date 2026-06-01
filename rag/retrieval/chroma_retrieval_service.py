from __future__ import annotations

from typing import Any, Dict, List, Optional

from utils.logger import get_logger

logger = get_logger(__name__)
RetrievalPipeline = None


class ChromaRetrievalService:
    """Wrapper around the existing Chroma-backed employee retrieval pipeline."""

    def __init__(self) -> None:
        global RetrievalPipeline
        if RetrievalPipeline is None:
            from rag.retriever import RetrievalPipeline as ExistingRetrievalPipeline

            RetrievalPipeline = ExistingRetrievalPipeline
        self.retrieval_pipeline = RetrievalPipeline()

    def retrieve_for_query(
        self,
        query: str,
        top_k: int = 5,
        availability_filter: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        filters = {"availability": availability_filter} if availability_filter else None
        logger.info(
            "Retrieving employee candidates from Chroma: top_k=%s filters=%s",
            top_k,
            filters,
        )
        return self.retrieval_pipeline.retrieve_employees(
            query=query,
            n_results=top_k,
            filters=filters,
        )
