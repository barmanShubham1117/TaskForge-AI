from agents.assigner.deterministic_reasoning import DeterministicReasoningGenerator
from agents.assigner.profile_scorer import CandidateProfileScore
from models.retrieval import RetrievalCandidate


def candidate(name="Pooja Chatterjee", role="Frontend Engineer", availability="High"):
    return RetrievalCandidate(
        employee_id="emp-1",
        name=name,
        role=role,
        skills=["React", "Next.js", "TypeScript"],
        availability=availability,
        experience=4,
        semantic_score=0.7,
        skill_overlap_score=0.8,
        combined_score=0.8,
        metadata={},
    )


def profile_score(matched_terms=None):
    return CandidateProfileScore(
        employee_id="emp-1",
        base_retrieval_score=0.8,
        role_fit_score=1.0,
        skill_fit_score=0.8,
        availability_score=1.0,
        experience_score=0.6,
        workload_score=0.5,
        final_score=0.8,
        disqualified=False,
        disqualification_reason="",
        matched_terms=matched_terms or ["react", "next js", "typescript", "javascript"],
    )


def test_reasoning_summary_generated_without_llm():
    summary = DeterministicReasoningGenerator().generate(candidate(), profile_score())

    assert summary.startswith("Assigned to Pooja Chatterjee")


def test_reasoning_summary_includes_role():
    summary = DeterministicReasoningGenerator().generate(candidate(), profile_score())

    assert "Frontend Engineer" in summary


def test_reasoning_summary_includes_up_to_three_matched_skills():
    summary = DeterministicReasoningGenerator().generate(candidate(), profile_score())

    assert "react, next js, and typescript" in summary
    assert "javascript" not in summary


def test_reasoning_summary_stays_within_limit():
    summary = DeterministicReasoningGenerator().generate(candidate(), profile_score())

    assert len(summary) <= 150


def test_long_names_and_roles_use_fallback_template():
    long_candidate = candidate(
        name="A Very Long Employee Name That Would Otherwise Make The Reasoning Summary Too Verbose",
        role="Senior Principal Frontend Platform Experience Engineer",
    )

    summary = DeterministicReasoningGenerator().generate(long_candidate, profile_score())

    assert len(summary) <= 150
