from dataclasses import dataclass
from typing import Dict


@dataclass
class ContextRelevanceResult:
    score: float
    per_task_scores: Dict[str, float]
    tasks_evaluated: int
    mean_semantic_score: float


@dataclass
class AssignmentConfidenceResult:
    score: float
    per_task_scores: Dict[str, float]
    skill_match_contribution: float
    retrieval_score_contribution: float
    workload_balance_contribution: float
    historical_fit_contribution: float


@dataclass
class RetrievalPrecisionResult:
    score: float
    relevant_chunks: int
    retrieved_chunks: int


@dataclass
class SprintBalanceResult:
    score: float
    per_sprint_points: Dict[str, int]
    max_points: int
    min_points: int
    mean_points: float


@dataclass
class WorkloadDistributionResult:
    score: float
    per_employee_points: Dict[str, int]
    mean_points: float
    std_dev: float


@dataclass
class EvaluationResult:
    context_relevance: ContextRelevanceResult
    assignment_confidence: AssignmentConfidenceResult
    retrieval_precision: RetrievalPrecisionResult
    sprint_balance: SprintBalanceResult
    workload_distribution: WorkloadDistributionResult
