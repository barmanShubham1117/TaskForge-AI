from agents.assigner.assignee_selector import SelectionResult
from agents.assigner.reasoning_generator import ReasoningGenerator
from models.retrieval import RetrievalCandidate


class FakeLLMService:
    def __init__(self, response):
        self.response = response
        self.calls = []

    def generate_sprint_plan(self, prompt, schema):
        self.calls.append((prompt, schema))
        return self.response


def make_candidate(overlap=0.5, experience=3):
    return RetrievalCandidate(
        employee_id="E1",
        name="Alice",
        role="Backend Developer",
        skills=["Python", "FastAPI"],
        availability="High",
        experience=experience,
        semantic_score=0.7,
        skill_overlap_score=overlap,
        combined_score=0.85,
        metadata={},
    )


def test_deterministic_reasoning_high_skill_match():
    generator = ReasoningGenerator(FakeLLMService({}))
    selection = SelectionResult("E1", "deterministic", False, 0.2)

    summary = generator.generate("T1", "Build API", selection, make_candidate(overlap=0.8), [])

    assert summary == "Assigned to Alice based on their Backend Developer role and the strongest available profile match with high availability."


def test_deterministic_reasoning_high_experience():
    generator = ReasoningGenerator(FakeLLMService({}))
    selection = SelectionResult("E1", "deterministic", False, 0.2)

    summary = generator.generate("T1", "Build API", selection, make_candidate(overlap=0.4, experience=6), [])

    assert summary == "Assigned to Alice based on their Backend Developer role and the strongest available profile match with high availability."


def test_llm_tiebreak_reasoning_stays_deterministic():
    llm = FakeLLMService(
        {"reasoning_summary": "Assigned to Alice for relevant backend skills."}
    )
    generator = ReasoningGenerator(llm)
    selection = SelectionResult("E1", "llm_tiebreak", True, 0.01)
    candidate = make_candidate()

    summary = generator.generate("T1", "Build API", selection, candidate, [candidate])

    assert summary == "Assigned to Alice based on their Backend Developer role and the strongest available profile match with high availability."
    assert len(llm.calls) == 0


def test_fallback_reasoning():
    generator = ReasoningGenerator(FakeLLMService({}))
    selection = SelectionResult("UNASSIGNED", "fallback", False, None)

    summary = generator.generate("T1", "Build API", selection, None, [])

    assert summary == "No suitable candidates found. Manual assignment required."


def test_llm_reasoning_is_not_called_for_long_llm_response():
    llm = FakeLLMService({"reasoning_summary": "x" * 151})
    generator = ReasoningGenerator(llm)
    selection = SelectionResult("E1", "llm_tiebreak", True, 0.01)

    summary = generator.generate("T1", "Build API", selection, make_candidate(), [])

    assert len(summary) <= 150
    assert len(llm.calls) == 0

