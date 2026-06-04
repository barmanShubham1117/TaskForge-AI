from typing import Callable, TypeVar

from models.evaluation.inputs import EvaluationInput
from models.evaluation.results import (
    AssignmentConfidenceResult,
    ContextRelevanceResult,
    EvaluationResult,
    RetrievalPrecisionResult,
    SprintBalanceResult,
    WorkloadDistributionResult,
)
from services.evaluation.assignment_confidence import AssignmentConfidenceScorer
from services.evaluation.context_relevance import ContextRelevanceScorer
from services.evaluation.retrieval_precision import RetrievalPrecisionScorer
from services.evaluation.sprint_balance import SprintBalanceScorer
from services.evaluation.workload_distribution import WorkloadDistributionScorer
from utils.logger import get_logger

logger = get_logger(__name__)

T = TypeVar("T")


class EvaluationError(Exception):
    """Base exception for evaluation errors."""


class ScorerError(EvaluationError):
    """Raised when an individual scorer fails."""


class EvaluationService:
    def __init__(self) -> None:
        self._context_relevance = ContextRelevanceScorer()
        self._assignment_confidence = AssignmentConfidenceScorer()
        self._retrieval_precision = RetrievalPrecisionScorer()
        self._sprint_balance = SprintBalanceScorer()
        self._workload_distribution = WorkloadDistributionScorer()

    def evaluate(self, inputs: EvaluationInput) -> EvaluationResult:
        context_relevance = self._safe_score(
            "context_relevance",
            lambda: self._context_relevance.score(inputs.retrieval_results),
            _fallback_context_relevance,
        )
        assignment_confidence = self._safe_score(
            "assignment_confidence",
            lambda: self._assignment_confidence.score(
                inputs.retrieval_results,
                inputs.assignment_results,
                inputs.employee_story_points,
                inputs.task_skills,
                inputs.employee_skills,
            ),
            _fallback_assignment_confidence,
        )
        retrieval_precision = self._safe_score(
            "retrieval_precision",
            lambda: self._retrieval_precision.score(inputs.retrieval_results),
            _fallback_retrieval_precision,
        )
        sprint_balance = self._safe_score(
            "sprint_balance",
            lambda: self._sprint_balance.score(inputs.sprint_plan),
            _fallback_sprint_balance,
        )
        workload_distribution = self._safe_score(
            "workload_distribution",
            lambda: self._workload_distribution.score(inputs.employee_story_points),
            _fallback_workload_distribution,
        )

        logger.info(
            "Evaluation complete - context_relevance=%.3f assignment_confidence=%.3f retrieval_precision=%.3f sprint_balance=%.1f workload_std_dev=%.3f",
            context_relevance.score,
            assignment_confidence.score,
            retrieval_precision.score,
            sprint_balance.score,
            workload_distribution.std_dev,
        )
        return EvaluationResult(
            context_relevance=context_relevance,
            assignment_confidence=assignment_confidence,
            retrieval_precision=retrieval_precision,
            sprint_balance=sprint_balance,
            workload_distribution=workload_distribution,
        )

    def _safe_score(
        self,
        scorer_name: str,
        scorer: Callable[[], T],
        fallback_factory: Callable[[], T],
    ) -> T:
        try:
            return scorer()
        except ScorerError as error:
            logger.error("Scorer %s failed: %s. Using fallback.", scorer_name, error)
            return fallback_factory()
        except Exception as error:  # noqa: BLE001
            logger.error("Scorer %s failed: %s. Using fallback.", scorer_name, error)
            return fallback_factory()


def _fallback_context_relevance() -> ContextRelevanceResult:
    return ContextRelevanceResult(
        score=0.5,
        per_task_scores={},
        tasks_evaluated=0,
        mean_semantic_score=0.5,
    )


def _fallback_assignment_confidence() -> AssignmentConfidenceResult:
    return AssignmentConfidenceResult(
        score=0.5,
        per_task_scores={},
        skill_match_contribution=0.0,
        retrieval_score_contribution=0.0,
        workload_balance_contribution=0.0,
        historical_fit_contribution=0.0,
    )


def _fallback_retrieval_precision() -> RetrievalPrecisionResult:
    return RetrievalPrecisionResult(score=0.5, relevant_chunks=0, retrieved_chunks=0)


def _fallback_sprint_balance() -> SprintBalanceResult:
    return SprintBalanceResult(
        score=50.0,
        per_sprint_points={},
        max_points=0,
        min_points=0,
        mean_points=0.0,
    )


def _fallback_workload_distribution() -> WorkloadDistributionResult:
    return WorkloadDistributionResult(
        score=0.0,
        per_employee_points={},
        mean_points=0.0,
        std_dev=0.0,
    )
