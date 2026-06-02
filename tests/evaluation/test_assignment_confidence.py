from models.assignment import AssignmentBatchResult
from services.evaluation.assignment_confidence import AssignmentConfidenceScorer
from tests.evaluation.conftest import make_assignment, make_candidate, make_retrieval_result


def score_single(
    required_skills,
    assigned_skills,
    candidate=None,
    assignee="emp-1",
    employee_story_points=None,
):
    candidate = candidate or make_candidate("emp-1", combined_score=1.0, metadata={"historical_fit": 1.0})
    retrieval_results = [make_retrieval_result("task-1", [candidate])]
    assignment_results = AssignmentBatchResult(
        assignments=[make_assignment("task-1", assignee)],
        total_tasks=1,
        successful_assignments=1,
        failed_task_ids=[],
    )
    return AssignmentConfidenceScorer().score(
        retrieval_results=retrieval_results,
        assignment_results=assignment_results,
        employee_story_points=employee_story_points or {assignee: 5},
        task_skills={"task-1": required_skills},
        employee_skills={assignee: assigned_skills},
    )


def test_full_skill_match_scores_1():
    result = score_single(["Python"], ["Python"])

    assert result.score == 1.0


def test_no_skill_match_scores_0():
    result = score_single(["Python"], ["React"])

    assert result.skill_match_contribution == 0.0
    assert result.score == 0.6


def test_partial_skill_match():
    result = score_single(["Python", "React"], ["Python"])

    assert result.skill_match_contribution == 0.2
    assert result.score == 0.8


def test_no_required_skills_is_neutral():
    result = score_single([], [])

    assert result.skill_match_contribution == 0.4
    assert result.score == 1.0


def test_unassigned_task_scores_low():
    result = score_single(
        ["Python"],
        [],
        candidate=make_candidate("emp-1", combined_score=0.9),
        assignee="UNASSIGNED",
        employee_story_points={"emp-1": 5},
    )

    assert result.score == 0.05


def test_workload_balance_component_overloaded_employee():
    result = score_single(
        ["Python"],
        ["Python"],
        employee_story_points={"emp-1": 10, "emp-2": 0},
    )

    assert result.workload_balance_contribution == 0.0
    assert result.score == 0.8


def test_workload_balance_component_even_distribution():
    result = score_single(
        ["Python"],
        ["Python"],
        employee_story_points={"emp-1": 5, "emp-2": 5},
    )

    assert result.workload_balance_contribution == 0.2
    assert result.score == 1.0


def test_historical_fit_defaults_to_neutral():
    result = score_single(["Python"], ["Python"], candidate=make_candidate("emp-1", combined_score=1.0))

    assert result.historical_fit_contribution == 0.05
    assert result.score == 0.95


def test_weighted_composite_formula():
    result = score_single(
        ["Python", "React"],
        ["Python"],
        candidate=make_candidate("emp-1", combined_score=0.5, metadata={"historical_fit": 0.2}),
        employee_story_points={"emp-1": 5, "emp-2": 5},
    )

    assert result.skill_match_contribution == 0.2
    assert result.retrieval_score_contribution == 0.15
    assert result.workload_balance_contribution == 0.2
    assert result.historical_fit_contribution == 0.02
    assert result.score == 0.57
