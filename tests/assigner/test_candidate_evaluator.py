from agents.assigner.candidate_evaluator import CandidateEvaluator
from models.retrieval import RetrievalCandidate


def make_candidate(employee_id: str, combined_score: float, overlap: float = 0.5, experience: int = 3):
    return RetrievalCandidate(
        employee_id=employee_id,
        name=f"Employee {employee_id}",
        role="Engineer",
        skills=["Python"],
        availability="Medium",
        experience=experience,
        semantic_score=0.5,
        skill_overlap_score=overlap,
        combined_score=combined_score,
        metadata={},
    )


def test_single_candidate_deterministic():
    evaluator = CandidateEvaluator()
    result = evaluator.evaluate([make_candidate("E1", 0.75)])

    assert result.needs_llm is False
    assert result.method == "deterministic"
    assert result.top_candidate.employee_id == "E1"
    assert result.score_margin is None


def test_clear_winner_deterministic():
    evaluator = CandidateEvaluator()
    result = evaluator.evaluate([make_candidate("E1", 0.90), make_candidate("E2", 0.70)])

    assert result.needs_llm is False
    assert result.method == "deterministic"
    assert result.top_candidate.employee_id == "E1"
    assert result.score_margin == 0.2


def test_close_scores_needs_llm():
    evaluator = CandidateEvaluator()
    result = evaluator.evaluate([make_candidate("E1", 0.85), make_candidate("E2", 0.75)])

    assert result.needs_llm is True
    assert result.method == "llm_tiebreak"
    assert len(result.top_candidates) == 2
    assert result.score_margin == 0.1


def test_no_candidates_fallback():
    evaluator = CandidateEvaluator()
    result = evaluator.evaluate([])

    assert result.needs_llm is False
    assert result.method == "fallback_unassigned"
    assert result.top_candidate is None


def test_custom_margin_threshold():
    evaluator = CandidateEvaluator()
    result = evaluator.evaluate([make_candidate("E1", 0.80), make_candidate("E2", 0.70)], margin_threshold=0.05)

    assert result.needs_llm is False
    assert result.method == "deterministic"
    assert result.top_candidate.employee_id == "E1"

