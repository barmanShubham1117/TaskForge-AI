from agents.assigner.profile_scorer import CandidateProfileScorer
from agents.assigner.task_classifier import TaskClassifier
from models.retrieval import RetrievalCandidate


def candidate(role="Frontend Engineer", skills=None, availability="High", experience=4):
    return RetrievalCandidate(
        employee_id="emp-1",
        name="Employee One",
        role=role,
        skills=skills or ["React", "Next.js"],
        availability=availability,
        experience=experience,
        semantic_score=0.7,
        skill_overlap_score=0.8,
        combined_score=0.8,
        metadata={"additional_info": ""},
    )


def score(task_text, test_candidate):
    classification = TaskClassifier().classify(task_text)
    return CandidateProfileScorer().score_candidate(test_candidate, classification)


def test_frontend_task_gives_frontend_engineer_role_fit_one():
    result = score("Build React Next.js frontend components", candidate(role="Frontend Engineer"))

    assert result.role_fit_score == 1.0


def test_frontend_task_gives_backend_engineer_role_fit_zero_without_frontend_skills():
    result = score(
        "Build React Next.js frontend components",
        candidate(role="Backend Engineer", skills=["Python", "FastAPI"]),
    )

    assert result.role_fit_score == 0.0


def test_full_stack_candidate_is_acceptable_for_frontend_and_backend():
    frontend_result = score("Build React frontend components", candidate(role="Full Stack Engineer"))
    backend_result = score("Build FastAPI backend endpoint", candidate(role="Full Stack Engineer"))

    assert frontend_result.role_fit_score == 0.75
    assert backend_result.role_fit_score == 0.75


def test_availability_scores():
    assert score("Build React frontend", candidate(availability="High")).availability_score == 1.0
    assert score("Build React frontend", candidate(availability="Medium")).availability_score == 0.7
    assert score("Build React frontend", candidate(availability="Low")).availability_score == 0.35


def test_experience_scores():
    assert score("Build React frontend", candidate(experience=8)).experience_score == 1.0
    assert score("Build React frontend", candidate(experience=4)).experience_score == 0.60


def test_backend_only_candidate_disqualified_for_frontend_task():
    result = score(
        "Build React Next.js frontend components",
        candidate(role="Backend Engineer", skills=["Python", "FastAPI"]),
    )

    assert result.disqualified is True
    assert result.disqualification_reason == "role_and_skill_mismatch"


def test_backend_candidate_not_disqualified_for_backend_task():
    result = score(
        "Build FastAPI backend endpoint",
        candidate(role="Backend Engineer", skills=["Python", "FastAPI"]),
    )

    assert result.disqualified is False


def test_no_disqualification_for_unknown_task():
    result = score(
        "Coordinate miscellaneous follow up items",
        candidate(role="Backend Engineer", skills=["Python"]),
    )

    assert result.disqualified is False


def test_all_candidates_weak_fit_retained():
    classification = TaskClassifier().classify("Build React Next.js frontend components")
    candidates = [
        candidate(role="Backend Engineer", skills=["Python"]),
        candidate(role="DevOps Engineer", skills=["Terraform"]),
    ]

    scores = CandidateProfileScorer().score_candidates(candidates, classification)

    assert all(score.disqualified is False for score in scores)
    assert all(score.disqualification_reason == "all_candidates_weak_fit" for score in scores)
