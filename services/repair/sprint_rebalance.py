from __future__ import annotations

from models.workspace.workspace_state_schema import SprintSchema, WorkspaceStateSchema


def move_tasks(
    state: WorkspaceStateSchema,
    source_sprint_id: str,
    target_sprint_id: str,
    task_ids: list[str],
) -> bool:
    source = _find_sprint(state, source_sprint_id)
    target = _find_sprint(state, target_sprint_id)
    moving = [task for task in source.tasks if task.task_id in task_ids]
    if not moving:
        return False

    moving_ids = {task.task_id for task in moving}
    source.tasks = [task for task in source.tasks if task.task_id not in moving_ids]
    target.tasks.extend(moving)
    return True


def _find_sprint(state: WorkspaceStateSchema, sprint_id: str) -> SprintSchema:
    for sprint in state.plan.sprints:
        if sprint.sprint_id == sprint_id:
            return sprint
    raise ValueError(f"Sprint not found: {sprint_id}")
