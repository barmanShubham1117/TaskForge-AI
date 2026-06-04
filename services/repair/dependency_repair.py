from __future__ import annotations

from models.workspace.workspace_state_schema import TaskSchema, WorkspaceStateSchema


def remove_invalid_dependencies(state: WorkspaceStateSchema, task: TaskSchema) -> bool:
    valid_task_ids = {
        candidate.task_id
        for sprint in state.plan.sprints
        for candidate in sprint.tasks
    }
    cleaned = [dependency for dependency in task.dependencies if dependency in valid_task_ids]
    if cleaned == task.dependencies:
        return False
    task.dependencies = cleaned
    return True
