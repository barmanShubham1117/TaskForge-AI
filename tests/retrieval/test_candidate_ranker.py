from rag.ranking.candidate_ranker import CandidateRanker


def raw_result(
    employee_id: str = "emp-1",
    skills=None,
    distance: float = 0.2,
    role: str = "Backend Engineer",
) -> dict:
    if skills is None:
        skills = ["Python", "FastAPI"]

    return {
        "id": employee_id,
        "distance": distance,
        "metadata": {
            "name": "Jane Smith",
            "role": role,
            "skills": skills,
            "availability": "High",
            "experience": 5,
        },
    }


def test_full_skill_overlap_scores_one() -> None:
    candidates = CandidateRanker().rank([raw_result()], ["python", "fastapi"])

    assert candidates[0].skill_overlap_score == 1.0


def test_zero_skill_overlap_scores_zero() -> None:
    candidates = CandidateRanker().rank([raw_result(skills=["React"])], ["python", "fastapi"])

    assert candidates[0].skill_overlap_score == 0.0


def test_partial_skill_overlap_scores_ratio() -> None:
    candidates = CandidateRanker().rank([raw_result(skills=["Python"])], ["python", "fastapi"])

    assert candidates[0].skill_overlap_score == 0.5


def test_role_terms_contribute_to_profile_overlap() -> None:
    candidates = CandidateRanker().rank(
        [raw_result(skills=["React"], distance=0.2, role="Frontend Engineer")],
        ["frontend", "react"],
    )

    assert candidates[0].skill_overlap_score == 1.0


def test_combined_score_uses_weighted_formula() -> None:
    candidates = CandidateRanker().rank([raw_result(distance=0.25)], ["python", "fastapi"])

    assert candidates[0].semantic_score == 0.75
    assert candidates[0].combined_score == 0.85


def test_candidates_sorted_by_combined_score_descending() -> None:
    candidates = CandidateRanker().rank(
        [
            raw_result(employee_id="emp-low", skills=["React"], distance=0.3),
            raw_result(employee_id="emp-high", skills=["Python", "FastAPI"], distance=0.1),
        ],
        ["python", "fastapi"],
    )

    assert [candidate.employee_id for candidate in candidates] == ["emp-high", "emp-low"]


def test_empty_raw_results_returns_empty_list() -> None:
    assert CandidateRanker().rank([], ["python"]) == []


def test_skills_stored_as_comma_separated_string_are_parsed() -> None:
    candidates = CandidateRanker().rank(
        [raw_result(skills="Python, FastAPI, PostgreSQL")],
        ["python"],
    )

    assert candidates[0].skills == ["Python", "FastAPI", "PostgreSQL"]
