import pytest

from models.repair import ApplyRepairRequest, RepairTarget, RepairType
from models.workspace.workspace_state_schema import (
    AssignmentSchema,
    SprintPlanSchema,
    SprintSchema,
    TaskSchema,
    WarningSchema,
    WorkspaceMetadataSchema,
    WorkspaceStateSchema,
)
from services.repair.assignment_repair import AssignmentRepairService
from services.repair.repair_engine import RepairEngine, RepairExecutionError


def _state() -> WorkspaceStateSchema:
    return WorkspaceStateSchema(
        workspace_id="ws-repair",
        metadata=WorkspaceMetadataSchema(workspace_id="ws-repair"),
        plan=SprintPlanSchema(
            project_name="Repair Project",
            sprints=[
                SprintSchema(
                    sprint_id="sprint-1",
                    title="Sprint 1",
                    tasks=[
                        TaskSchema(
                            task_id="task-api",
                            title="Build backend API",
                            description="Implement FastAPI endpoints",
                            assignee="UNASSIGNED",
                            story_points=5,
                            dependencies=["missing-task"],
                            confidence_score=0.1,
                        ),
                        TaskSchema(
                            task_id="task-small",
                            title="Polish copy",
                            story_points=1,
                        ),
                    ],
                ),
                SprintSchema(sprint_id="sprint-2", title="Sprint 2", tasks=[]),
            ],
        ),
        assignments=[
            AssignmentSchema(task_id="task-api", employee_id="UNASSIGNED", reasoning="")
        ],
        warnings=[
            WarningSchema(
                warning_id="w-1",
                code="UNASSIGNED_TASK",
                severity="warning",
                message="Task has no assignee.",
            )
        ],
    )


def test_assignment_repair_updates_task_assignment_and_history():
    engine = RepairEngine(
        assignment_repair=AssignmentRepairService(
            employee_provider=lambda: [
                {
                    "id": "dev-1",
                    "document": "Backend Engineer with FastAPI and API experience",
                    "metadata": {"role": "Backend Engineer"},
                }
            ]
        )
    )

    updated, action = engine.apply(
        _state(),
        ApplyRepairRequest(
            repair_type=RepairType.RERANK_ASSIGNMENT,
            target=RepairTarget(task_id="task-api"),
            repair_id="repair-task-api-assignment",
        ),
    )

    task = updated.plan.sprints[0].tasks[0]
    assert task.assignee == "dev-1"
    assert task.confidence_score >= 0.35
    assert updated.assignments[0].employee_id == "dev-1"
    assert action.action_type == "RERANK_ASSIGNMENT"
    assert updated.repair_actions[-1] == action
    assert updated.reasoning[-1].event_type == "REPAIR"


def test_dependency_repair_removes_invalid_dependency_only():
    updated, _ = RepairEngine().apply(
        _state(),
        ApplyRepairRequest(
            repair_type=RepairType.REPAIR_DEPENDENCIES,
            target=RepairTarget(task_id="task-api"),
        ),
    )

    assert updated.plan.sprints[0].tasks[0].dependencies == []


def test_rebalance_repair_moves_target_task():
    updated, _ = RepairEngine().apply(
        _state(),
        ApplyRepairRequest(
            repair_type=RepairType.REBALANCE_SPRINT,
            target=RepairTarget(
                source_sprint_id="sprint-1",
                target_sprint_id="sprint-2",
                task_ids=["task-small"],
            ),
        ),
    )

    assert [task.task_id for task in updated.plan.sprints[0].tasks] == ["task-api"]
    assert [task.task_id for task in updated.plan.sprints[1].tasks] == ["task-small"]


def test_assignment_repair_returns_no_safe_change_without_employee_match():
    engine = RepairEngine(
        assignment_repair=AssignmentRepairService(employee_provider=lambda: [])
    )

    with pytest.raises(RepairExecutionError) as error:
        engine.apply(
            _state(),
            ApplyRepairRequest(
                repair_type=RepairType.RERANK_ASSIGNMENT,
                target=RepairTarget(task_id="task-api"),
            ),
        )

    assert error.value.code == "REPAIR_NO_SAFE_CHANGE"


def test_qa_ownership_repair_creates_validation_task_when_missing():
    engine = RepairEngine(
        assignment_repair=AssignmentRepairService(
            employee_provider=lambda: [
                {
                    "id": "qa-1",
                    "document": "QA Engineer with test automation and Playwright experience",
                    "metadata": {"role": "QA Engineer"},
                }
            ]
        )
    )
    state = _state()
    state.plan.sprints[0].tasks = [
        TaskSchema(task_id="task-api", title="Build API", story_points=5),
        TaskSchema(task_id="task-ui", title="Build UI", story_points=3),
    ]

    updated, action = engine.apply(
        state,
        ApplyRepairRequest(
            repair_type=RepairType.ADD_QA_OWNERSHIP,
            target=RepairTarget(sprint_id="sprint-1"),
            repair_id="repair-sprint-1-qa-ownership",
        ),
    )

    created = updated.plan.sprints[0].tasks[-1]
    assert created.task_id == "sprint-1-qa-validation"
    assert created.title == "QA validation for Sprint 1"
    assert created.assignee == "qa-1"
    assert created.story_points == 2
    assert updated.assignments[-1].task_id == created.task_id
    assert updated.assignments[-1].employee_id == "qa-1"
    assert action.affected_entities == [created.task_id, "qa-1"]


def test_qa_ownership_repair_does_not_create_task_without_qa_employee():
    engine = RepairEngine(
        assignment_repair=AssignmentRepairService(employee_provider=lambda: [])
    )
    state = _state()
    original_task_count = len(state.plan.sprints[0].tasks)

    with pytest.raises(RepairExecutionError) as error:
        engine.apply(
            state,
            ApplyRepairRequest(
                repair_type=RepairType.ADD_QA_OWNERSHIP,
                target=RepairTarget(sprint_id="sprint-1"),
            ),
        )

    assert error.value.code == "REPAIR_NO_SAFE_CHANGE"
    assert len(state.plan.sprints[0].tasks) == original_task_count
