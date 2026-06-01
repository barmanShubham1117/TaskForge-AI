from models.retrieval import RetrievalCandidate
from rag.retrieval.result_formatter import RetrievalResultFormatter


def make_candidate() -> RetrievalCandidate:
    return RetrievalCandidate(
        employee_id="emp-1",
        name="Jane Smith",
        role="Backend Engineer",
        skills=["Python"],
        availability="High",
        experience=5,
        semantic_score=0.8,
        skill_overlap_score=1.0,
        combined_score=0.88,
        metadata={"name": "Jane Smith"},
    )


def test_format_returns_task_result_with_task_id_and_query() -> None:
    result = RetrievalResultFormatter().format(
        task_id="task-1",
        query_used="python api",
        ranked_candidates=[make_candidate()],
        top_k_requested=5,
        filters_applied={},
    )

    assert result.task_id == "task-1"
    assert result.query_used == "python api"


def test_top_k_returned_matches_candidate_count() -> None:
    result = RetrievalResultFormatter().format(
        task_id="task-1",
        query_used="python api",
        ranked_candidates=[make_candidate()],
        top_k_requested=5,
        filters_applied={},
    )

    assert result.retrieval_metadata.top_k_returned == 1


def test_filters_applied_defaults_to_empty_dict() -> None:
    result = RetrievalResultFormatter().format(
        task_id="task-1",
        query_used="python api",
        ranked_candidates=[],
        top_k_requested=5,
        filters_applied={},
    )

    assert result.retrieval_metadata.filters_applied == {}


def test_empty_candidates_produces_valid_result() -> None:
    result = RetrievalResultFormatter().format(
        task_id="task-1",
        query_used="python api",
        ranked_candidates=[],
        top_k_requested=5,
        filters_applied={},
    )

    assert result.candidates == []
    assert result.retrieval_metadata.top_k_returned == 0


def test_collection_name_defaults_to_employees() -> None:
    result = RetrievalResultFormatter().format(
        task_id="task-1",
        query_used="python api",
        ranked_candidates=[],
        top_k_requested=5,
        filters_applied={},
    )

    assert result.retrieval_metadata.collection_name == "employees"
