from __future__ import annotations

from models.export import ExportMode, ExportProvider, TrelloExportOptions
from models.workspace.workspace_state_schema import (
    SprintPlanSchema,
    SprintSchema,
    TaskSchema,
    WorkspaceMetadataSchema,
    WorkspaceStateSchema,
)
from services.export.mapper import ExportMapper
from services.export.validation import ExportValidationService


def test_export_mapper_includes_required_task_metadata() -> None:
    workspace = _workspace()
    plan = ExportMapper().build_board_plan(
        workspace,
        ExportProvider.TRELLO,
        ExportMode.CREATE_NEW_BOARD,
        TrelloExportOptions(),
    )

    card = plan.lists[0].cards[0]

    assert plan.name == "Demo Project - TaskForge Plan"
    assert "Task ID: task-1" in card.description
    assert "Sprint: Sprint 1 (sprint-1)" in card.description
    assert "Build API endpoint." in card.description
    assert "Assignee: Priya" in card.description
    assert "Priority: high" in card.description
    assert "Story Points: 5" in card.description
    assert "Dependencies: task-0" in card.description
    assert "Backend ownership is strongest for this work." in card.description


def test_export_validation_warns_for_invalid_dependencies_without_blocking() -> None:
    result = ExportValidationService().validate(_workspace())

    assert result.ready is True
    assert any(warning.code == "EXPORT_INVALID_DEPENDENCIES" for warning in result.warnings)
    assert result.preview["task_count"] == 1


def _workspace() -> WorkspaceStateSchema:
    return WorkspaceStateSchema(
        workspace_id="workspace-1",
        metadata=WorkspaceMetadataSchema(workspace_id="workspace-1"),
        plan=SprintPlanSchema(
            project_name="Demo Project",
            sprints=[
                SprintSchema(
                    sprint_id="sprint-1",
                    title="Sprint 1",
                    tasks=[
                        TaskSchema(
                            task_id="task-1",
                            title="Build API",
                            description="Build API endpoint.",
                            assignee="Priya",
                            priority="high",
                            story_points=5,
                            dependencies=["task-0"],
                            reasoning_summary="Backend ownership is strongest for this work.",
                        )
                    ],
                )
            ],
        ),
    )
