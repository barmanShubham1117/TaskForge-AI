from __future__ import annotations

from models.sprint_model import TaskPlan
from rag.retrieval import retrieval_pipeline
from rag.retrieval.retrieval_pipeline import TaskRetrieverPipeline


class FakeRetrievalService:
    def __init__(self) -> None:
        self.calls = []

    def retrieve_for_query(self, query: str, top_k: int = 5, availability_filter=None) -> list[dict]:
        self.calls.append(
            {
                "query": query,
                "top_k": top_k,
                "availability_filter": availability_filter,
            }
        )
        return [
            {
                "id": "emp-1",
                "distance": 0.2,
                "metadata": {
                    "name": "Jane Smith",
                    "role": "Backend Engineer",
                    "skills": ["Python", "FastAPI"],
                    "availability": "High",
                    "experience": 5,
                },
            }
        ]


class FakeRetrievalServiceFactory:
    last_instance = None

    def __new__(cls):
        instance = FakeRetrievalService()
        cls.last_instance = instance
        return instance


def make_task(
    task_id: str = "task-1",
    title: str = "Build Python API",
    description: str = "Use FastAPI",
    epic_id: str = "backend",
) -> TaskPlan:
    return TaskPlan(
        id=task_id,
        epic_id=epic_id,
        title=title,
        description=description,
        priority="high",
        dependencies=[],
        story_points=3,
        sprint_id="sprint-1",
    )


def test_batch_of_tasks_returns_one_result_per_task(monkeypatch) -> None:
    monkeypatch.setattr(
        retrieval_pipeline,
        "ChromaRetrievalService",
        FakeRetrievalServiceFactory,
    )
    pipeline = TaskRetrieverPipeline()

    batch = pipeline.retrieve_for_tasks([make_task("task-1"), make_task("task-2")])

    assert len(batch.results) == 2
    assert batch.total_tasks == 2
    assert batch.successful_retrievals == 2


def test_failed_task_is_recorded_without_crashing_batch(monkeypatch) -> None:
    monkeypatch.setattr(
        retrieval_pipeline,
        "ChromaRetrievalService",
        FakeRetrievalServiceFactory,
    )
    pipeline = TaskRetrieverPipeline()

    batch = pipeline.retrieve_for_tasks(
        [
            make_task("task-1"),
            make_task("task-empty", title="", description="", epic_id=""),
        ]
    )

    assert [result.task_id for result in batch.results] == ["task-1"]
    assert batch.failed_task_ids == ["task-empty"]
    assert batch.successful_retrievals == 1


def test_top_k_parameter_is_forwarded_to_retrieval_service(monkeypatch) -> None:
    monkeypatch.setattr(
        retrieval_pipeline,
        "ChromaRetrievalService",
        FakeRetrievalServiceFactory,
    )
    pipeline = TaskRetrieverPipeline()

    pipeline.retrieve_for_tasks([make_task()], top_k=7, availability_filter="High")

    fake_service = FakeRetrievalServiceFactory.last_instance
    assert fake_service.calls[0]["top_k"] == 7
    assert fake_service.calls[0]["availability_filter"] == "High"


def test_empty_task_list_returns_empty_batch_result(monkeypatch) -> None:
    monkeypatch.setattr(
        retrieval_pipeline,
        "ChromaRetrievalService",
        FakeRetrievalServiceFactory,
    )
    batch = TaskRetrieverPipeline().retrieve_for_tasks([])

    assert batch.results == []
    assert batch.total_tasks == 0
    assert batch.successful_retrievals == 0
    assert batch.failed_task_ids == []
