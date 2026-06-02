from services.evaluation.context_relevance import ContextRelevanceScorer


def test_single_task_uses_top_candidate_score(task_retrieval_results_with_candidates):
    result = ContextRelevanceScorer().score([task_retrieval_results_with_candidates[0]])

    assert result.score == 0.8
    assert result.per_task_scores["task-1"] == 0.8


def test_mean_score_across_multiple_tasks(task_retrieval_results_with_candidates):
    result = ContextRelevanceScorer().score(task_retrieval_results_with_candidates)

    assert result.score == 0.75
    assert result.tasks_evaluated == 2


def test_empty_candidates_scores_zero(task_retrieval_results_empty):
    result = ContextRelevanceScorer().score([task_retrieval_results_empty[0]])

    assert result.score == 0.0
    assert result.per_task_scores["task-1"] == 0.0


def test_mixed_empty_and_populated_candidates(
    task_retrieval_results_with_candidates,
    task_retrieval_results_empty,
):
    result = ContextRelevanceScorer().score(
        [task_retrieval_results_with_candidates[0], task_retrieval_results_empty[1]]
    )

    assert result.score == 0.4
    assert result.per_task_scores == {"task-1": 0.8, "task-2": 0.0}
