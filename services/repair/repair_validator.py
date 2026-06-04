from __future__ import annotations

from models.repair import ApplyRepairRequest, RepairType
from models.workspace.workspace_state_schema import TaskSchema, WorkspaceStateSchema


class RepairValidationError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class RepairValidator:
    def validate(self, state: WorkspaceStateSchema, request: ApplyRepairRequest) -> None:
        if request.repair_type in {
            RepairType.RERANK_ASSIGNMENT,
            RepairType.REPAIR_DEPENDENCIES,
            RepairType.MARK_REVIEW_REQUIRED,
        }:
            if not request.target.task_id:
                raise RepairValidationError("REPAIR_INVALID_TARGET", "Repair target requires task_id.")
            _find_task(state, request.target.task_id)
            return

        if request.repair_type == RepairType.ADD_QA_OWNERSHIP:
            if request.target.task_id:
                _find_task(state, request.target.task_id)
                return
            if request.target.sprint_id:
                _find_sprint(state, request.target.sprint_id)
                return
            raise RepairValidationError(
                "REPAIR_INVALID_TARGET",
                "QA ownership repair requires task_id or sprint_id.",
            )

        if request.repair_type == RepairType.REBALANCE_SPRINT:
            if not request.target.source_sprint_id or not request.target.target_sprint_id:
                raise RepairValidationError(
                    "REPAIR_INVALID_TARGET",
                    "Rebalance repair requires source_sprint_id and target_sprint_id.",
                )
            if request.target.source_sprint_id == request.target.target_sprint_id:
                raise RepairValidationError(
                    "REPAIR_INVALID_TARGET",
                    "Source and target sprints must be different.",
                )
            source = _find_sprint(state, request.target.source_sprint_id)
            _find_sprint(state, request.target.target_sprint_id)
            if not request.target.task_ids:
                raise RepairValidationError("REPAIR_INVALID_TARGET", "Rebalance repair requires task_ids.")
            source_task_ids = {task.task_id for task in source.tasks}
            missing = [task_id for task_id in request.target.task_ids if task_id not in source_task_ids]
            if missing:
                raise RepairValidationError(
                    "REPAIR_INVALID_TARGET",
                    f"Task is not in the source sprint: {missing[0]}",
                )
            return

        raise RepairValidationError("REPAIR_UNSUPPORTED", "Repair type is not supported.")


def _find_task(state: WorkspaceStateSchema, task_id: str) -> TaskSchema:
    for sprint in state.plan.sprints:
        for task in sprint.tasks:
            if task.task_id == task_id:
                return task
    raise RepairValidationError("REPAIR_INVALID_TARGET", f"Task not found: {task_id}")


def _find_sprint(state: WorkspaceStateSchema, sprint_id: str):
    for sprint in state.plan.sprints:
        if sprint.sprint_id == sprint_id:
            return sprint
    raise RepairValidationError("REPAIR_INVALID_TARGET", f"Sprint not found: {sprint_id}")
