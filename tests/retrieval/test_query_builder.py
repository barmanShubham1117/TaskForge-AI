import pytest

from models.sprint_model import TaskPlan
from rag.retrieval.query_builder import TaskQueryBuilder


def make_task(
    title: str = "Build FastAPI endpoint",
    description: str = "Create Python API for task retrieval.",
    epic_id: str = "backend",
) -> TaskPlan:
    return TaskPlan(
        id="task-1",
        epic_id=epic_id,
        title=title,
        description=description,
        priority="high",
        dependencies=[],
        story_points=3,
        sprint_id="sprint-1",
    )


def test_build_query_with_all_fields() -> None:
    query = TaskQueryBuilder().build_query(make_task())

    assert query == "Build FastAPI endpoint Create Python API for task retrieval. backend"


def test_build_query_with_empty_description_uses_title() -> None:
    query = TaskQueryBuilder().build_query(make_task(description="", epic_id=""))

    assert query == "Build FastAPI endpoint"


def test_build_query_empty_fields_raises_value_error() -> None:
    with pytest.raises(ValueError, match="Cannot build query from empty task fields"):
        TaskQueryBuilder().build_query(make_task(title="", description="", epic_id=""))


def test_extract_skill_terms_returns_lowercase_tokens() -> None:
    terms = TaskQueryBuilder().extract_skill_terms(
        make_task(title="React/FastAPI", description="Build API, tests.", epic_id="Full-Stack")
    )

    assert terms == ["react", "fastapi", "build", "api", "tests", "full", "stack"]


def test_extract_skill_terms_empty_task_returns_empty_list() -> None:
    terms = TaskQueryBuilder().extract_skill_terms(make_task(title="", description="", epic_id=""))

    assert terms == []
