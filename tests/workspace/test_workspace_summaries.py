from __future__ import annotations

from models.workspace.workspace_state_schema import (
    SprintPlanSchema,
    WorkspaceMetadataSchema,
    WorkspaceStateSchema,
)
from services.workspace.summaries import build_workspace_summary


def test_summary_preserves_specific_project_name() -> None:
    state = WorkspaceStateSchema(
        workspace_id="ws-specific",
        metadata=WorkspaceMetadataSchema(workspace_id="ws-specific"),
        transcript={"summary": "Ignored transcript summary"},
        plan=SprintPlanSchema(project_name="Razorpay Billing Portal"),
    )

    summary = build_workspace_summary(state)

    assert summary.project_name == "Razorpay Billing Portal"


def test_summary_uses_transcript_summary_when_project_name_is_generic() -> None:
    state = WorkspaceStateSchema(
        workspace_id="ws-generic",
        metadata=WorkspaceMetadataSchema(workspace_id="ws-generic"),
        transcript={"summary": "Build Clerk authentication and onboarding"},
        plan=SprintPlanSchema(project_name="TaskForge Plan"),
    )

    summary = build_workspace_summary(state)

    assert summary.project_name == "Build Clerk authentication and onboarding"


def test_summary_uses_project_marker_from_transcript_text() -> None:
    state = WorkspaceStateSchema(
        workspace_id="ws-marker",
        metadata=WorkspaceMetadataSchema(workspace_id="ws-marker"),
        transcript={"text": "Project: Internal HR Portal\nAdd onboarding workflows."},
        plan=SprintPlanSchema(project_name="TaskForge Plan"),
    )

    summary = build_workspace_summary(state)

    assert summary.project_name == "Internal HR Portal"
