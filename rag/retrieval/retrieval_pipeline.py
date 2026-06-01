from __future__ import annotations

from typing import List, Optional

from models.retrieval import RetrievalBatchResult
from models.sprint_model import TaskPlan
from rag.ranking import CandidateRanker
from rag.retrieval.chroma_retrieval_service import ChromaRetrievalService
from rag.retrieval.query_builder import TaskQueryBuilder
from rag.retrieval.result_formatter import RetrievalResultFormatter
from utils.logger import get_logger

logger = get_logger(__name__)


class TaskRetrieverPipeline:
    """Public entry point for retrieving ranked employee candidates per task."""

    def __init__(self) -> None:
        self.query_builder = TaskQueryBuilder()
        self.retrieval_service = ChromaRetrievalService()
        self.ranker = CandidateRanker()
        self.formatter = RetrievalResultFormatter()

    def retrieve_for_tasks(
        self,
        tasks: List[TaskPlan],
        top_k: int = 5,
        availability_filter: Optional[str] = None,
    ) -> RetrievalBatchResult:
        results = []
        failed_task_ids = []
        filters_applied = {"availability": availability_filter} if availability_filter else {}

        logger.info(
            "Starting task retrieval batch: total_tasks=%s top_k=%s filters=%s",
            len(tasks),
            top_k,
            filters_applied,
        )

        for task in tasks:
            try:
                logger.debug("Starting retrieval for task_id=%s", task.id)
                query = self.query_builder.build_query(task)
                skill_terms = self.query_builder.extract_skill_terms(task)
                raw_results = self.retrieval_service.retrieve_for_query(
                    query=query,
                    top_k=top_k,
                    availability_filter=availability_filter,
                )
                ranked_candidates = self.ranker.rank(raw_results, skill_terms)
                results.append(
                    self.formatter.format(
                        task_id=task.id,
                        query_used=query,
                        ranked_candidates=ranked_candidates,
                        top_k_requested=top_k,
                        filters_applied=filters_applied,
                    )
                )
                logger.info(
                    "Completed retrieval for task_id=%s candidates=%s",
                    task.id,
                    len(ranked_candidates),
                )
            except Exception as error:
                logger.error("Retrieval failed for task_id=%s: %s", task.id, error)
                failed_task_ids.append(task.id)

        return RetrievalBatchResult(
            results=results,
            total_tasks=len(tasks),
            successful_retrievals=len(results),
            failed_task_ids=failed_task_ids,
        )
