import pytest
from typing import Dict, Optional

from models.validation.inputs import ValidationInput
from models.workspace.evaluation import EvaluationSummary
from models.workspace.sprint import Sprint, SprintPlan
from models.workspace.task import Task


def make_task(
    task_id: str,
    title: str,
    assignee: Optional[str] = "emp-1",
    dependencies=None,
    story_points: int = 3,
) -> Task:
    return Task(
        task_id=task_id,
        title=title,
        assignee=assignee,
        dependencies=dependencies or [],
        story_points=story_points,
    )


@pytest.fixture
def clean_sprint_plan() -> SprintPlan:
    return SprintPlan(
        project_name="TaskForge",
        sprints=[
            Sprint(
                sprint_id="sprint-1",
                title="Sprint 1",
                tasks=[
                    make_task("task-1", "Build API"),
                    make_task("task-2", "QA test API", dependencies=["task-1"]),
                ],
            ),
            Sprint(
                sprint_id="sprint-2",
                title="Sprint 2",
                tasks=[
                    make_task("task-3", "Build UI"),
                    make_task("task-4", "Review UI quality", dependencies=["task-3"]),
                ],
            ),
        ],
    )


@pytest.fixture
def plan_with_missing_dependency() -> SprintPlan:
    return SprintPlan(
        project_name="TaskForge",
        sprints=[
            Sprint(
                sprint_id="sprint-1",
                title="Sprint 1",
                tasks=[
                    make_task("task-1", "Build API", dependencies=["task-missing"]),
                    make_task("task-2", "QA test API", dependencies=["task-1"]),
                ],
            )
        ],
    )


@pytest.fixture
def plan_with_unassigned_task() -> SprintPlan:
    return SprintPlan(
        project_name="TaskForge",
        sprints=[
            Sprint(
                sprint_id="sprint-1",
                title="Sprint 1",
                tasks=[
                    make_task("task-1", "Build API", assignee=None),
                    make_task("task-2", "QA test API"),
                ],
            )
        ],
    )


@pytest.fixture
def plan_with_no_qa_sprint() -> SprintPlan:
    return SprintPlan(
        project_name="TaskForge",
        sprints=[
            Sprint(
                sprint_id="sprint-1",
                title="Sprint 1",
                tasks=[
                    make_task("task-1", "Build API"),
                    make_task("task-2", "Build UI"),
                ],
            )
        ],
    )


@pytest.fixture
def evaluation_good() -> EvaluationSummary:
    return EvaluationSummary(
        context_relevance=0.8,
        assignment_confidence=0.75,
        retrieval_precision=0.8,
        sprint_balance=80.0,
        workload_distribution=0.8,
    )


@pytest.fixture
def evaluation_poor() -> EvaluationSummary:
    return EvaluationSummary(
        context_relevance=0.5,
        assignment_confidence=0.5,
        retrieval_precision=0.3,
        sprint_balance=30.0,
        workload_distribution=0.4,
    )


@pytest.fixture
def per_task_confidence_high() -> Dict[str, float]:
    return {
        "task-1": 0.9,
        "task-2": 0.85,
        "task-3": 0.8,
        "task-4": 0.75,
    }


@pytest.fixture
def per_task_confidence_low() -> Dict[str, float]:
    return {
        "task-1": 0.4,
        "task-2": 0.5,
    }


@pytest.fixture
def validation_input_clean(
    clean_sprint_plan,
    evaluation_good,
    per_task_confidence_high,
) -> ValidationInput:
    return ValidationInput(
        sprint_plan=clean_sprint_plan,
        evaluation=evaluation_good,
        per_task_confidence=per_task_confidence_high,
    )


@pytest.fixture
def validation_input_all_failing(
    evaluation_poor,
    per_task_confidence_low,
) -> ValidationInput:
    plan = SprintPlan(
        project_name="TaskForge",
        sprints=[
            Sprint(
                sprint_id="sprint-1",
                title="Sprint 1",
                tasks=[
                    make_task(
                        "task-1",
                        "Build API",
                        assignee=None,
                        dependencies=["task-missing"],
                    ),
                    make_task("task-2", "Build UI"),
                ],
            )
        ],
    )
    return ValidationInput(
        sprint_plan=plan,
        evaluation=evaluation_poor,
        per_task_confidence=per_task_confidence_low,
    )
