from dataclasses import dataclass

from models.evaluation.results import EvaluationResult


@dataclass
class EvaluationSummary:
    context_relevance: float = 0.0
    assignment_confidence: float = 0.0
    retrieval_precision: float = 0.0
    sprint_balance: float = 0.0
    workload_distribution: float = 0.0


__all__ = ["EvaluationResult", "EvaluationSummary"]
