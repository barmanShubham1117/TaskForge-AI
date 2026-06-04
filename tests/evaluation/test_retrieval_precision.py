from services.evaluation.retrieval_precision import RetrievalPrecisionScorer
from tests.evaluation.conftest import make_candidate, make_retrieval_result


def test_all_candidates_above_threshold():
    retrieval_results = [
        make_retrieval_result(
            "task-1",
            [make_candidate("emp-1", combined_score=0.8), make_candidate("emp-2", combined_score=0.6)],
        )
    ]

    result = RetrievalPrecisionScorer().score(retrieval_results)

    assert result.score == 1.0
    assert result.relevant_chunks == 2
    assert result.retrieved_chunks == 2


def test_no_candidates_above_threshold():
    retrieval_results = [
        make_retrieval_result(
            "task-1",
            [make_candidate("emp-1", combined_score=0.4), make_candidate("emp-2", combined_score=0.2)],
        )
    ]

    result = RetrievalPrecisionScorer().score(retrieval_results)

    assert result.score == 0.0
    assert result.relevant_chunks == 0


def test_mixed_relevance(task_retrieval_results_with_candidates):
    result = RetrievalPrecisionScorer().score(task_retrieval_results_with_candidates)

    assert result.score == 0.5
    assert result.relevant_chunks == 2
    assert result.retrieved_chunks == 4


def test_empty_retrieval_results_returns_zero():
    result = RetrievalPrecisionScorer().score([])

    assert result.score == 0.0
    assert result.relevant_chunks == 0
    assert result.retrieved_chunks == 0


def test_custom_relevance_threshold(task_retrieval_results_with_candidates):
    result = RetrievalPrecisionScorer().score(
        task_retrieval_results_with_candidates,
        relevance_threshold=0.85,
    )

    assert result.score == 0.25
    assert result.relevant_chunks == 1
