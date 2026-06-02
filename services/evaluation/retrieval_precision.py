from typing import List

from models.evaluation.results import RetrievalPrecisionResult
from models.retrieval import TaskRetrievalResult
from utils.logger import get_logger

logger = get_logger(__name__)


class RetrievalPrecisionScorer:
    def score(
        self,
        retrieval_results: List[TaskRetrievalResult],
        relevance_threshold: float = 0.5,
    ) -> RetrievalPrecisionResult:
        retrieved_chunks = 0
        relevant_chunks = 0

        for result in retrieval_results:
            retrieved_chunks += len(result.candidates)
            relevant_chunks += sum(
                1 for candidate in result.candidates if candidate.combined_score >= relevance_threshold
            )

        if retrieved_chunks == 0:
            logger.warning("RetrievalPrecisionScorer found no retrieved chunks, returning 0.0")
            return RetrievalPrecisionResult(score=0.0, relevant_chunks=0, retrieved_chunks=0)

        score = relevant_chunks / retrieved_chunks
        return RetrievalPrecisionResult(
            score=_clamp(score),
            relevant_chunks=relevant_chunks,
            retrieved_chunks=retrieved_chunks,
        )


def _clamp(value: float) -> float:
    return max(0.0, min(1.0, float(value)))
