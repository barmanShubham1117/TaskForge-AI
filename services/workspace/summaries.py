from __future__ import annotations

from models.workspace.workspace_state_schema import (
    WorkspaceStateSchema,
    WorkspaceSummarySchema,
)

GENERIC_PROJECT_NAMES = {"TaskForge Plan", "TaskForge", "Sprint Planning Workspace"}


def build_workspace_summary(
    state: WorkspaceStateSchema,
    *,
    created_at: str | None = None,
    updated_at: str | None = None,
) -> WorkspaceSummarySchema:
    metadata = state.metadata
    task_count = sum(len(sprint.tasks) for sprint in state.plan.sprints)
    project_name = _display_project_name(state)

    return WorkspaceSummarySchema(
        workspace_id=state.workspace_id,
        workspace_name=metadata.workspace_name,
        project_name=project_name,
        created_at=metadata.created_at or created_at,
        updated_at=metadata.updated_at or updated_at or state.status.last_updated or None,
        status_phase=state.status.phase,
        sprint_count=len(state.plan.sprints),
        task_count=task_count,
        warning_count=len(state.warnings),
    )


def _display_project_name(state: WorkspaceStateSchema) -> str:
    project_name = (state.plan.project_name or "").strip()
    if project_name and project_name not in GENERIC_PROJECT_NAMES:
        return project_name

    transcript_title = _title_from_transcript(state.transcript)
    if transcript_title:
        return transcript_title

    if state.metadata.workspace_name:
        return state.metadata.workspace_name

    return project_name or state.workspace_id


def _title_from_transcript(transcript: dict) -> str | None:
    for key in ("summary", "title", "project_name"):
        value = transcript.get(key)
        if isinstance(value, str) and value.strip():
            return _truncate_title(value.strip())

    text = transcript.get("text")
    if not isinstance(text, str) or not text.strip():
        return None

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return None

    for line in lines[:8]:
        lowered = line.lower()
        for marker in ("project:", "project name:", "app:", "product:", "build:"):
            if lowered.startswith(marker):
                return _truncate_title(line.split(":", 1)[1].strip())

    first_sentence = lines[0].split(".", 1)[0].strip()
    return _truncate_title(first_sentence)


def _truncate_title(value: str, limit: int = 64) -> str:
    cleaned = " ".join(value.split())
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 3].rstrip() + "..."
