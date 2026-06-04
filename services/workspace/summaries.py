from __future__ import annotations

from models.workspace.workspace_state_schema import (
    WorkspaceStateSchema,
    WorkspaceSummarySchema,
)


def build_workspace_summary(
    state: WorkspaceStateSchema,
    *,
    created_at: str | None = None,
    updated_at: str | None = None,
) -> WorkspaceSummarySchema:
    metadata = state.metadata
    task_count = sum(len(sprint.tasks) for sprint in state.plan.sprints)

    return WorkspaceSummarySchema(
        workspace_id=state.workspace_id,
        workspace_name=metadata.workspace_name,
        project_name=state.plan.project_name,
        created_at=metadata.created_at or created_at,
        updated_at=metadata.updated_at or updated_at or state.status.last_updated or None,
        status_phase=state.status.phase,
        sprint_count=len(state.plan.sprints),
        task_count=task_count,
        warning_count=len(state.warnings),
    )
