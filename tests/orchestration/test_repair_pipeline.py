from __future__ import annotations

from unittest.mock import MagicMock

from app.orchestration.repair_pipeline import RepairPipeline
from models.repair import ApplyRepairRequest, RepairTarget, RepairType
from models.workspace.workspace_state_schema import (
    EvaluationSummarySchema,
    SprintPlanSchema,
    SprintSchema,
    TaskSchema,
    WarningSchema,
    WorkspaceMetadataSchema,
    WorkspaceStateSchema,
)
from services.repair.assignment_repair import AssignmentRepairService
from services.repair.repair_engine import RepairEngine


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
                            story_points=3,
                            confidence_score=0.1,
                        )
                    ],
                )
            ],
        ),
        evaluation=EvaluationSummarySchema(sprint_balance=100),
        warnings=[
            WarningSchema(
                warning_id="w-1",
                code="UNASSIGNED_TASK",
                severity="warning",
                message="Task has no assignee.",
            )
        ],
    )


def _pipeline(state: WorkspaceStateSchema | None):
    retrieval = MagicMock()
    retrieval.get_workspace.return_value = state
    storage = MagicMock()
    return RepairPipeline(
        retrieval_service=retrieval,
        storage_service=storage,
        repair_engine=RepairEngine(
            assignment_repair=AssignmentRepairService(
                employee_provider=lambda: [
                    {
                        "id": "backend-1",
                        "document": "Backend Engineer FastAPI API",
                        "metadata": {"role": "Backend Engineer"},
                    },
                    {
                        "id": "qa-1",
                        "document": "QA Engineer test automation Playwright testing",
                        "metadata": {"role": "QA Engineer"},
                    }
                ]
            )
        ),
    ), storage


def test_list_candidates_returns_workspace_repairs():
    pipeline, _ = _pipeline(_state())

    response = pipeline.list_candidates("ws-repair")

    assert response.success is True
    assert response.metadata["repair_count"] == 1
    assert response.repairs[0].repair_type == RepairType.RERANK_ASSIGNMENT


def test_apply_repair_persists_updated_workspace():
    pipeline, storage = _pipeline(_state())

    response = pipeline.apply_repair(
        "ws-repair",
        ApplyRepairRequest(
            repair_type=RepairType.RERANK_ASSIGNMENT,
            target=RepairTarget(task_id="task-api"),
        ),
    )

    assert response.success is True
    assert response.workspace is not None
    assert response.workspace.plan.sprints[0].tasks[0].assignee == "backend-1"
    storage.update_workspace.assert_called_once()


def test_apply_repair_missing_workspace_does_not_persist():
    pipeline, storage = _pipeline(None)

    response = pipeline.apply_repair(
        "missing",
        ApplyRepairRequest(
            repair_type=RepairType.RERANK_ASSIGNMENT,
            target=RepairTarget(task_id="task-api"),
        ),
    )

    assert response.success is False
    assert response.errors[0].code == "WORKSPACE_NOT_FOUND"
    storage.update_workspace.assert_not_called()


def test_apply_qa_repair_creates_task_and_refreshes_missing_qa_warning():
    state = _state()
    state.plan.sprints[0].tasks = [
        TaskSchema(task_id="task-api", title="Build API", story_points=3),
        TaskSchema(task_id="task-ui", title="Build UI", story_points=2),
    ]
    state.warnings = [
        WarningSchema(
            warning_id="w-qa",
            code="MISSING_QA_OWNERSHIP",
            severity="warning",
            message="Sprint has no QA task.",
        )
    ]
    pipeline, storage = _pipeline(state)

    response = pipeline.apply_repair(
        "ws-repair",
        ApplyRepairRequest(
            repair_type=RepairType.ADD_QA_OWNERSHIP,
            target=RepairTarget(sprint_id="sprint-1"),
        ),
    )

    assert response.success is True
    assert response.workspace is not None
    assert response.workspace.plan.sprints[0].tasks[-1].title == "QA validation for Sprint 1"
    assert response.workspace.plan.sprints[0].tasks[-1].assignee == "qa-1"
    assert "MISSING_QA_OWNERSHIP" not in {
        warning.code for warning in response.workspace.warnings
    }
    storage.update_workspace.assert_called_once()
