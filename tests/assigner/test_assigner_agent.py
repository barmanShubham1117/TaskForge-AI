from agents.assigner_agent import AssignerAgent
from models.retrieval import RetrievalCandidate, RetrievalMetadata, TaskRetrievalResult


class FakeLLMService:
    def __init__(self, responses=None):
        self.responses = list(responses or [])
        self.calls = []

    def generate_sprint_plan(self, prompt, schema):
        self.calls.append((prompt, schema))
        if self.responses:
            return self.responses.pop(0)
        return {"selected_employee_id": "E1"}


def make_candidate(employee_id, combined_score, overlap=0.5, experience=3):
    return RetrievalCandidate(
        employee_id=employee_id,
        name="Employee " + employee_id,
        role="Engineer",
        skills=["Python"],
        availability="High",
        experience=experience,
        semantic_score=0.7,
        skill_overlap_score=overlap,
        combined_score=combined_score,
        metadata={},
    )


def make_retrieval_result(task_id, candidates):
    return TaskRetrievalResult(
        task_id=task_id,
        query_used="Build a Python API",
        candidates=candidates,
        retrieval_metadata=RetrievalMetadata(
            top_k_requested=3,
            top_k_returned=len(candidates),
            filters_applied={},
            collection_name="employees",
        ),
    )


def test_assign_single_task():
    agent = AssignerAgent(llm_service=FakeLLMService())
    retrieval_result = make_retrieval_result("T1", [make_candidate("E1", 0.9, overlap=0.8)])

    decision = agent.assign_single(retrieval_result)

    assert decision.task_id == "T1"
    assert decision.assignee == "E1"
    assert decision.selection_metadata.selection_method == "deterministic"
    assert decision.selection_metadata.candidates_evaluated == 1
    assert decision.selection_metadata.llm_used is False


def test_assign_batch_all_success():
    agent = AssignerAgent(llm_service=FakeLLMService())
    retrieval_results = [
        make_retrieval_result("T1", [make_candidate("E1", 0.9)]),
        make_retrieval_result("T2", [make_candidate("E2", 0.8)]),
    ]

    result = agent.assign_batch(retrieval_results)

    assert result.total_tasks == 2
    assert result.successful_assignments == 2
    assert result.failed_task_ids == []
    assert [assignment.assignee for assignment in result.assignments] == ["E1", "E2"]


def test_assign_batch_partial_failure():
    agent = AssignerAgent(llm_service=FakeLLMService())
    retrieval_results = [
        make_retrieval_result("T1", [make_candidate("E1", 0.9)]),
        make_retrieval_result("T2", [make_candidate("E2", 0.8)]),
    ]
    original_assign_single = agent.assign_single

    def fail_second(retrieval_result):
        if retrieval_result.task_id == "T2":
            raise RuntimeError("boom")
        return original_assign_single(retrieval_result)

    agent.assign_single = fail_second

    result = agent.assign_batch(retrieval_results)

    assert result.total_tasks == 2
    assert result.successful_assignments == 1
    assert result.failed_task_ids == ["T2"]


def test_metadata_population():
    llm = FakeLLMService(
        [
            {"selected_employee_id": "E2"},
            {"reasoning_summary": "Assigned to Employee E2 for relevant skills."},
        ]
    )
    agent = AssignerAgent(llm_service=llm)
    retrieval_result = make_retrieval_result(
        "T1",
        [make_candidate("E1", 0.82), make_candidate("E2", 0.81)],
    )

    decision = agent.assign_single(retrieval_result)

    assert decision.assignee == "E2"
    assert decision.selection_metadata.selection_method == "llm_tiebreak"
    assert decision.selection_metadata.candidates_evaluated == 2
    assert round(decision.selection_metadata.top_candidate_score, 3) == 0.501
    assert round(decision.selection_metadata.score_margin, 3) == 0.003
    assert decision.selection_metadata.llm_used is True
    assert len(llm.calls) == 1


def test_failed_task_ids_tracking():
    agent = AssignerAgent(llm_service=FakeLLMService())
    retrieval_result = make_retrieval_result("T1", [])

    result = agent.assign_batch([retrieval_result])

    assert result.total_tasks == 1
    assert result.successful_assignments == 1
    assert result.failed_task_ids == []
    assert result.assignments[0].assignee == "UNASSIGNED"

