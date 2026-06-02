from typing import List

from models.evaluation.results import ContextRelevanceResult
from models.retrieval import TaskRetrievalResult
from utils.logger import get_logger

logger = get_logger(__name__)


class ContextRelevanceScorer:
    def score(
        self,
        retrieval_results: List[TaskRetrievalResult],
    ) -> ContextRelevanceResult:
        if not retrieval_results:
            logger.warning("ContextRelevanceScorer received empty input, returning neutral score")
            return ContextRelevanceResult(
                score=0.5,
                per_task_scores={},
                tasks_evaluated=0,
                mean_semantic_score=0.5,
            )

        per_task_scores = {}
        for result in retrieval_results:
            if result.candidates:
                per_task_scores[result.task_id] = _clamp(result.candidates[0].semantic_score)
            else:
                per_task_scores[result.task_id] = 0.0

        score = sum(per_task_scores.values()) / len(per_task_scores)
        logger.debug("Context relevance per-task scores: %s", per_task_scores)
        return ContextRelevanceResult(
            score=_clamp(score),
            per_task_scores=per_task_scores,
            tasks_evaluated=len(per_task_scores),
            mean_semantic_score=_clamp(score),
        )


def _clamp(value: float) -> float:
    return max(0.0, min(1.0, float(value)))
