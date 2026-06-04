from models.workspace.sprint import SprintPlan
from services.evaluation.sprint_balance import SprintBalanceScorer


def test_equal_sprints_scores_100(balanced_sprint_plan):
    result = SprintBalanceScorer().score(balanced_sprint_plan)

    assert result.score == 100.0
    assert result.per_sprint_points == {"sprint-1": 4, "sprint-2": 4}


def test_all_work_in_one_sprint_scores_0(imbalanced_sprint_plan):
    imbalanced_sprint_plan.sprints[0].tasks[0].story_points = 0

    result = SprintBalanceScorer().score(imbalanced_sprint_plan)

    assert result.score == 0.0


def test_partial_imbalance(imbalanced_sprint_plan):
    result = SprintBalanceScorer().score(imbalanced_sprint_plan)

    assert result.score == 20.0
    assert result.max_points == 10
    assert result.min_points == 2
    assert result.mean_points == 6.0


def test_empty_sprint_plan():
    result = SprintBalanceScorer().score(SprintPlan(project_name="Empty"))

    assert result.score == 100.0
    assert result.per_sprint_points == {}


def test_zero_story_points_all_sprints(balanced_sprint_plan):
    for sprint in balanced_sprint_plan.sprints:
        for task in sprint.tasks:
            task.story_points = 0

    result = SprintBalanceScorer().score(balanced_sprint_plan)

    assert result.score == 100.0
    assert result.max_points == 0
