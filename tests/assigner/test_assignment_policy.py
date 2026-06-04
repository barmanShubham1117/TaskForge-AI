from agents.assigner.assignment_policy import AssignmentPolicy
from agents.assigner.profile_scorer import CandidateProfileScore
from models.retrieval import RetrievalCandidate


def candidate(employee_id):
    return RetrievalCandidate(
        employee_id=employee_id,
        name=f"Employee {employee_id}",
        role="Frontend Engineer",
        skills=["React"],
        availability="High",
        experience=4,
        semantic_score=0.7,
        skill_overlap_score=0.8,
        combined_score=0.8,
        metadata={},
    )


def score(employee_id, final, role=1.0, skill=0.5, disqualified=False):
    return CandidateProfileScore(
        employee_id=employee_id,
        base_retrieval_score=0.8,
        role_fit_score=role,
        skill_fit_score=skill,
        availability_score=1.0,
        experience_score=0.6,
        workload_score=0.5,
        final_score=final,
        disqualified=disqualified,
        disqualification_reason="role_and_skill_mismatch" if disqualified else "",
        matched_terms=["react"],
    )


def test_clear_role_and_skill_match_assigns_deterministically():
    result = AssignmentPolicy().decide(
        [candidate("E1"), candidate("E2")],
        [score("E1", 0.72, role=0.75, skill=0.4), score("E2", 0.6)],
    )

    assert result.needs_llm is False
    assert result.method == "deterministic"
    assert result.top_candidate.employee_id == "E1"


def test_top_preferred_role_and_skill_fit_assigns_deterministically():
    result = AssignmentPolicy().decide(
        [candidate("E1"), candidate("E2")],
        [score("E1", 0.63, role=1.0, skill=0.5), score("E2", 0.62, role=0.75, skill=0.5)],
    )

    assert result.needs_llm is False
    assert result.reason == "preferred_role_skill_fit"


def test_large_margin_assigns_deterministically():
    result = AssignmentPolicy().decide(
        [candidate("E1"), candidate("E2")],
        [score("E1", 0.59, role=0.75, skill=0.2), score("E2", 0.50, role=0.75, skill=0.2)],
    )

    assert result.needs_llm is False
    assert result.reason == "clear_score_margin"


def test_ambiguous_strong_candidates_trigger_llm():
    result = AssignmentPolicy().decide(
        [candidate("E1"), candidate("E2")],
        [score("E1", 0.60, role=0.75, skill=0.3), score("E2", 0.59, role=0.75, skill=0.3)],
    )

    assert result.needs_llm is True
    assert result.method == "llm_tiebreak"


def test_no_candidates_returns_unassigned_policy():
    result = AssignmentPolicy().decide([], [])

    assert result.needs_llm is False
    assert result.method == "fallback_unassigned"
    assert result.top_candidate is None


def test_weak_candidates_do_not_call_llm():
    result = AssignmentPolicy().decide(
        [candidate("E1"), candidate("E2")],
        [score("E1", 0.44, role=0.0, skill=0.1), score("E2", 0.43, role=0.0, skill=0.1)],
    )

    assert result.needs_llm is False
    assert result.method == "fallback_low_confidence"
