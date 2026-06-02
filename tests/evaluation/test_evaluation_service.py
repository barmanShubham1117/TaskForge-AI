from dataclasses import is_dataclass

from models.assignment import AssignmentBatchResult
from models.evaluation.inputs import EvaluationInput
from models.evaluation.results import EvaluationResult
from models.workspace.evaluation import EvaluationResult as WorkspaceEvaluationResult
from models.workspace.sprint import SprintPlan
from services.evaluation.evaluation_service import EvaluationService


class FailingScorer:
    def score(self, *args, **kwargs):
        raise RuntimeError("boom")


def test_evaluate_returns_all_five_metrics(evaluation_input_complete):
    result = EvaluationService().evaluate(evaluation_input_complete)

    assert result.context_relevance.score == 0.75
    assert result.assignment_confidence.score > 0
    assert result.retrieval_precision.score == 0.5
    assert result.sprint_balance.score == 100.0
    assert result.workload_distribution.score == 0.0


def test_scorer_failure_returns_neutral_fallback(evaluation_input_complete):
    service = EvaluationService()
    service._context_relevance = FailingScorer()

    result = service.evaluate(evaluation_input_complete)

    assert result.context_relevance.score == 0.5
    assert result.assignment_confidence.score > 0


def test_evaluate_with_minimal_valid_input():
    inputs = EvaluationInput(
        sprint_plan=SprintPlan(project_name="Empty"),
        retrieval_results=[],
        assignment_results=AssignmentBatchResult(),
    )

    result = EvaluationService().evaluate(inputs)

    assert result.context_relevance.score == 0.5
    assert result.assignment_confidence.score == 0.5
    assert result.retrieval_precision.score == 0.0
    assert result.sprint_balance.score == 100.0
    assert result.workload_distribution.score == 0.0


def test_result_conforms_to_output_contract(evaluation_input_complete):
    result = EvaluationService().evaluate(evaluation_input_complete)

    assert isinstance(result, EvaluationResult)
    assert is_dataclass(result.context_relevance)
    assert is_dataclass(result.assignment_confidence)
    assert is_dataclass(result.retrieval_precision)
    assert is_dataclass(result.sprint_balance)
    assert is_dataclass(result.workload_distribution)
    assert WorkspaceEvaluationResult is EvaluationResult
