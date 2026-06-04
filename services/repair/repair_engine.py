from __future__ import annotations

from datetime import datetime, timezone

from models.repair import ApplyRepairRequest, RepairType
from models.workspace.workspace_state_schema import (
    AssignmentSchema,
    ReasoningEventSchema,
    RepairActionSchema,
    SprintSchema,
    TaskSchema,
    WorkspaceStateSchema,
)
from services.repair.assignment_repair import AssignmentRepairService
from services.repair.dependency_repair import remove_invalid_dependencies
from services.repair.sprint_rebalance import move_tasks


class RepairExecutionError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class RepairEngine:
    def __init__(self, assignment_repair: AssignmentRepairService | None = None) -> None:
        self._assignment_repair = assignment_repair or AssignmentRepairService()

    def apply(self, state: WorkspaceStateSchema, request: ApplyRepairRequest) -> tuple[WorkspaceStateSchema, RepairActionSchema]:
        updated = state.model_copy(deep=True)
        repair_id = request.repair_id or _default_repair_id(request)

        if request.repair_type == RepairType.RERANK_ASSIGNMENT:
            task = _find_task(updated, request.target.task_id or "")
            assignee, score, reason = self._assignment_repair.choose_best_assignee(
                title=task.title,
                description=task.description,
                current_assignee=task.assignee,
            )
            if assignee is None:
                raise RepairExecutionError(
                    "REPAIR_NO_SAFE_CHANGE",
                    "No deterministic assignment candidate could safely improve this task.",
                )
            task.assignee = assignee
            task.confidence_score = max(task.confidence_score, score)
            task.reasoning_summary = reason
            _upsert_assignment(updated, task.task_id, assignee, reason)
            summary = f"Updated assignment for {task.task_id} using deterministic profile matching."
            affected_entities = [task.task_id, assignee]

        elif request.repair_type == RepairType.ADD_QA_OWNERSHIP:
            if request.target.task_id:
                sprint, existing_qa_task = _find_task_with_sprint(
                    updated,
                    request.target.task_id,
                )
            else:
                sprint = _find_sprint(updated, request.target.sprint_id or "")
                existing_qa_task = _first_qa_task(sprint)
            task_title = (
                existing_qa_task.title
                if existing_qa_task is not None
                else f"QA validation for {sprint.title}"
            )
            task_description = (
                existing_qa_task.description
                if existing_qa_task is not None
                else f"Validate sprint deliverables for {sprint.title}, including acceptance checks and regression review."
            )
            assignee, score, reason = self._assignment_repair.choose_best_assignee(
                title=task_title,
                description=task_description,
                require_qa=True,
                current_assignee=existing_qa_task.assignee if existing_qa_task is not None else None,
            )
            if assignee is None:
                raise RepairExecutionError(
                    "REPAIR_NO_SAFE_CHANGE",
                    "No QA-capable employee profile was available for this repair.",
                )
            task = existing_qa_task or _create_qa_task(sprint, assignee, score, reason)
            task.assignee = assignee
            task.confidence_score = max(task.confidence_score, score)
            task.reasoning_summary = reason
            _upsert_assignment(updated, task.task_id, assignee, reason)
            summary = f"Added QA validation work and ownership for {task.task_id}."
            affected_entities = [task.task_id, assignee]

        elif request.repair_type == RepairType.REBALANCE_SPRINT:
            changed = move_tasks(
                updated,
                request.target.source_sprint_id or "",
                request.target.target_sprint_id or "",
                request.target.task_ids,
            )
            if not changed:
                raise RepairExecutionError("REPAIR_NO_SAFE_CHANGE", "No safe sprint movement was available.")
            summary = (
                "Moved task(s) "
                f"{', '.join(request.target.task_ids)} from {request.target.source_sprint_id} "
                f"to {request.target.target_sprint_id}."
            )
            affected_entities = [
                request.target.source_sprint_id or "",
                request.target.target_sprint_id or "",
                *request.target.task_ids,
            ]

        elif request.repair_type == RepairType.REPAIR_DEPENDENCIES:
            task = _find_task(updated, request.target.task_id or "")
            changed = remove_invalid_dependencies(updated, task)
            if not changed:
                raise RepairExecutionError(
                    "REPAIR_NO_SAFE_CHANGE",
                    "No invalid dependency references were found for this task.",
                )
            summary = f"Removed invalid dependency references from {task.task_id}."
            affected_entities = [task.task_id]

        elif request.repair_type == RepairType.MARK_REVIEW_REQUIRED:
            task = _find_task(updated, request.target.task_id or "")
            summary = request.target.reason or f"Marked {task.task_id} for human review."
            affected_entities = [task.task_id]

        else:
            raise RepairExecutionError("REPAIR_UNSUPPORTED", "Repair type is not supported.")

        action = RepairActionSchema(
            repair_id=repair_id,
            action_type=request.repair_type.value,
            reason=summary,
            affected_entities=[entity for entity in affected_entities if entity],
        )
        updated.repair_actions.append(action)
        updated.reasoning.append(
            ReasoningEventSchema(
                timestamp=_utc_now(),
                event_type="REPAIR",
                title="Repair Applied",
                summary=summary,
            )
        )
        updated.status.last_updated = _utc_now()
        updated.metadata.updated_at = updated.status.last_updated
        return updated, action


def _find_task(state: WorkspaceStateSchema, task_id: str) -> TaskSchema:
    for sprint in state.plan.sprints:
        for task in sprint.tasks:
            if task.task_id == task_id:
                return task
    raise RepairExecutionError("REPAIR_INVALID_TARGET", f"Task not found: {task_id}")


def _find_sprint(state: WorkspaceStateSchema, sprint_id: str) -> SprintSchema:
    for sprint in state.plan.sprints:
        if sprint.sprint_id == sprint_id:
            return sprint
    raise RepairExecutionError("REPAIR_INVALID_TARGET", f"Sprint not found: {sprint_id}")


def _find_task_with_sprint(
    state: WorkspaceStateSchema,
    task_id: str,
) -> tuple[SprintSchema, TaskSchema]:
    for sprint in state.plan.sprints:
        for task in sprint.tasks:
            if task.task_id == task_id:
                return sprint, task
    raise RepairExecutionError("REPAIR_INVALID_TARGET", f"Task not found: {task_id}")


def _first_qa_task(sprint: SprintSchema) -> TaskSchema | None:
    qa_terms = ("qa", "test", "testing", "validation", "review")
    for task in sprint.tasks:
        text = f"{task.title} {task.description}".lower()
        if any(term in text for term in qa_terms):
            return task
    return None


def _create_qa_task(
    sprint: SprintSchema,
    assignee: str,
    confidence_score: float,
    reasoning: str,
) -> TaskSchema:
    task_id = _unique_task_id(sprint, f"{sprint.sprint_id}-qa-validation")
    task = TaskSchema(
        task_id=task_id,
        title=f"QA validation for {sprint.title}",
        description=(
            f"Validate sprint deliverables for {sprint.title}, including acceptance checks "
            "and regression review."
        ),
        assignee=assignee,
        priority="medium",
        story_points=2,
        dependencies=[],
        reasoning_summary=reasoning,
        confidence_score=confidence_score,
    )
    sprint.tasks.append(task)
    return task


def _unique_task_id(sprint: SprintSchema, base_id: str) -> str:
    existing = {task.task_id for task in sprint.tasks}
    if base_id not in existing:
        return base_id
    index = 2
    while f"{base_id}-{index}" in existing:
        index += 1
    return f"{base_id}-{index}"


def _upsert_assignment(
    state: WorkspaceStateSchema,
    task_id: str,
    assignee: str,
    reasoning: str,
) -> None:
    for assignment in state.assignments:
        if assignment.task_id == task_id:
            assignment.employee_id = assignee
            assignment.reasoning = reasoning
            return
    state.assignments.append(
        AssignmentSchema(task_id=task_id, employee_id=assignee, reasoning=reasoning)
    )


def _default_repair_id(request: ApplyRepairRequest) -> str:
    target = request.target.task_id or request.target.source_sprint_id or "workspace"
    return f"repair-{target}-{request.repair_type.value.lower()}"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
