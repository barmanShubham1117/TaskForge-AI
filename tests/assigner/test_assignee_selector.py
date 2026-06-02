from agents.assigner.assignee_selector import AssigneeSelector
from agents.assigner.candidate_evaluator import EvaluationResult
from models.retrieval import RetrievalCandidate


class FakeLLMService:
    def __init__(self, response):
        self.response = response
        self.calls = []

    def generate_sprint_plan(self, prompt, schema):
        self.calls.append((prompt, schema))
        return self.response


def make_candidate(employee_id, combined_score):
    return RetrievalCandidate(
        employee_id=employee_id,
        name="Employee " + employee_id,
        role="Engineer",
        skills=["Python"],
        availability="High",
        experience=4,
        semantic_score=0.7,
        skill_overlap_score=0.8,
        combined_score=combined_score,
        metadata={},
    )


def test_deterministic_selection():
    llm = FakeLLMService({"selected_employee_id": "E2"})
    selector = AssigneeSelector(llm)
    candidate = make_candidate("E1", 0.9)
    evaluation = EvaluationResult(
        needs_llm=False,
        method="deterministic",
        top_candidate=candidate,
        score_margin=0.2,
    )

    result = selector.select("T1", "Build API", evaluation)

    assert result.assignee == "E1"
    assert result.method == "deterministic"
    assert result.llm_used is False
    assert result.score_margin == 0.2
    assert llm.calls == []


def test_llm_tiebreak_selection():
    llm = FakeLLMService({"selected_employee_id": "E2"})
    selector = AssigneeSelector(llm)
    candidates = [make_candidate("E1", 0.82), make_candidate("E2", 0.81)]
    evaluation = EvaluationResult(
        needs_llm=True,
        method="llm_tiebreak",
        top_candidates=candidates,
        score_margin=0.01,
    )

    result = selector.select("T1", "Build API", evaluation)

    assert result.assignee == "E2"
    assert result.method == "llm_tiebreak"
    assert result.llm_used is True
    assert len(llm.calls) == 1


def test_fallback_unassigned():
    llm = FakeLLMService({"selected_employee_id": "E1"})
    selector = AssigneeSelector(llm)
    evaluation = EvaluationResult(needs_llm=False, method="fallback_unassigned")

    result = selector.select("T1", "Build API", evaluation)

    assert result.assignee == "UNASSIGNED"
    assert result.method == "fallback"
    assert result.llm_used is False
    assert llm.calls == []


def test_invalid_llm_response_handling():
    llm = FakeLLMService({})
    selector = AssigneeSelector(llm)
    candidates = [make_candidate("E1", 0.82), make_candidate("E2", 0.81)]
    evaluation = EvaluationResult(
        needs_llm=True,
        method="llm_tiebreak",
        top_candidates=candidates,
        score_margin=0.01,
    )

    result = selector.select("T1", "Build API", evaluation)

    assert result.assignee == "E1"
    assert result.method == "fallback"
    assert result.llm_used is True


def test_llm_selects_invalid_employee_id():
    llm = FakeLLMService({"selected_employee_id": "E9"})
    selector = AssigneeSelector(llm)
    candidates = [make_candidate("E1", 0.82), make_candidate("E2", 0.81)]
    evaluation = EvaluationResult(
        needs_llm=True,
        method="llm_tiebreak",
        top_candidates=candidates,
        score_margin=0.01,
    )

    result = selector.select("T1", "Build API", evaluation)

    assert result.assignee == "E1"
    assert result.method == "fallback"
    assert result.llm_used is True

