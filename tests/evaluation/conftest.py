import pytest

from models.assignment import AssignmentBatchResult, AssignmentDecision, SelectionMetadata
from models.evaluation.inputs import EvaluationInput
from models.retrieval import RetrievalCandidate, RetrievalMetadata, TaskRetrievalResult
from models.workspace.sprint import Sprint, SprintPlan
from models.workspace.task import Task


def make_candidate(
    employee_id: str,
    semantic_score: float = 0.8,
    combined_score: float = 0.9,
    skills=None,
    metadata=None,
) -> RetrievalCandidate:
    return RetrievalCandidate(
        employee_id=employee_id,
        name="Employee " + employee_id,
        role="Engineer",
        skills=skills or ["Python"],
        availability="High",
        experience=5,
        semantic_score=semantic_score,
        skill_overlap_score=0.8,
        combined_score=combined_score,
        metadata=metadata or {},
    )


def make_retrieval_result(task_id: str, candidates) -> TaskRetrievalResult:
    return TaskRetrievalResult(
        task_id=task_id,
        query_used="Build backend workflow",
        candidates=candidates,
        retrieval_metadata=RetrievalMetadata(
            top_k_requested=3,
            top_k_returned=len(candidates),
            filters_applied={},
            collection_name="employees",
        ),
    )


def make_assignment(task_id: str, assignee: str) -> AssignmentDecision:
    return AssignmentDecision(
        task_id=task_id,
        assignee=assignee,
        reasoning_summary="Assigned by deterministic test fixture.",
        selection_metadata=SelectionMetadata(
            selection_method="deterministic",
            candidates_evaluated=1,
            top_candidate_score=0.9,
            score_margin=0.2,
            llm_used=False,
        ),
    )


@pytest.fixture
def minimal_sprint_plan() -> SprintPlan:
    return SprintPlan(
        project_name="TaskForge",
        sprints=[
            Sprint(
                sprint_id="sprint-1",
                title="Sprint 1",
                tasks=[
                    Task(task_id="task-1", title="Build API", story_points=3),
                    Task(task_id="task-2", title="Build UI", story_points=5),
                ],
            )
        ],
    )


@pytest.fixture
def balanced_sprint_plan() -> SprintPlan:
    return SprintPlan(
        project_name="TaskForge",
        sprints=[
            Sprint(
                sprint_id="sprint-1",
                title="Sprint 1",
                tasks=[Task(task_id="task-1", title="Build API", story_points=4)],
            ),
            Sprint(
                sprint_id="sprint-2",
                title="Sprint 2",
                tasks=[Task(task_id="task-2", title="Build UI", story_points=4)],
            ),
        ],
    )


@pytest.fixture
def imbalanced_sprint_plan() -> SprintPlan:
    return SprintPlan(
        project_name="TaskForge",
        sprints=[
            Sprint(
                sprint_id="sprint-1",
                title="Sprint 1",
                tasks=[Task(task_id="task-1", title="Small task", story_points=2)],
            ),
            Sprint(
                sprint_id="sprint-2",
                title="Sprint 2",
                tasks=[Task(task_id="task-2", title="Large task", story_points=10)],
            ),
        ],
    )


@pytest.fixture
def task_retrieval_results_with_candidates():
    return [
        make_retrieval_result(
            "task-1",
            [
                make_candidate("emp-1", semantic_score=0.8, combined_score=0.9, metadata={"historical_fit": 0.7}),
                make_candidate("emp-2", semantic_score=0.6, combined_score=0.4),
            ],
        ),
        make_retrieval_result(
            "task-2",
            [
                make_candidate("emp-2", semantic_score=0.7, combined_score=0.8),
                make_candidate("emp-1", semantic_score=0.5, combined_score=0.3),
            ],
        ),
    ]


@pytest.fixture
def task_retrieval_results_empty():
    return [
        make_retrieval_result("task-1", []),
        make_retrieval_result("task-2", []),
    ]


@pytest.fixture
def assignment_batch_result() -> AssignmentBatchResult:
    return AssignmentBatchResult(
        assignments=[
            make_assignment("task-1", "emp-1"),
            make_assignment("task-2", "emp-2"),
        ],
        total_tasks=2,
        successful_assignments=2,
        failed_task_ids=[],
    )


@pytest.fixture
def evaluation_input_complete(
    balanced_sprint_plan,
    task_retrieval_results_with_candidates,
    assignment_batch_result,
) -> EvaluationInput:
    return EvaluationInput(
        sprint_plan=balanced_sprint_plan,
        retrieval_results=task_retrieval_results_with_candidates,
        assignment_results=assignment_batch_result,
        employee_story_points={"emp-1": 4, "emp-2": 4},
        task_skills={"task-1": ["Python"], "task-2": ["React"]},
        employee_skills={"emp-1": ["Python", "FastAPI"], "emp-2": ["React", "TypeScript"]},
    )
