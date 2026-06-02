from __future__ import annotations

from app.orchestration.workspace_assembler import WorkspaceAssembler
from models.workspace.workspace_state_schema import ReasoningEventSchema


def assemble_workspace(
    mock_clarification_artifact,
    mock_planner_output,
    mock_assignment_batch,
    mock_evaluation_result,
    mock_validation_result,
):
    return WorkspaceAssembler().assemble(
        workspace_id="workspace-1",
        transcript="Build TaskForge Phase 2.",
        clarification_artifact=mock_clarification_artifact,
        planner_output=mock_planner_output,
        assignment_batch=mock_assignment_batch,
        evaluation_result=mock_evaluation_result,
        validation_result=mock_validation_result,
        reasoning_events=[
            ReasoningEventSchema(
                timestamp="2026-06-02T00:00:00Z",
                event_type="ANALYSIS",
                title="Transcript Analysis",
                summary="Clarification complete. 0 gap(s) detected.",
            )
        ],
    )


def test_assemble_sets_workspace_id(
    mock_clarification_artifact,
    mock_planner_output,
    mock_assignment_batch,
    mock_evaluation_result,
    mock_validation_result,
):
    workspace = assemble_workspace(
        mock_clarification_artifact,
        mock_planner_output,
        mock_assignment_batch,
        mock_evaluation_result,
        mock_validation_result,
    )

    assert workspace.workspace_id == "workspace-1"
    assert workspace.metadata.workspace_id == "workspace-1"


def test_assemble_maps_planner_output_to_sprint_plan_schema(
    mock_clarification_artifact,
    mock_planner_output,
    mock_assignment_batch,
    mock_evaluation_result,
    mock_validation_result,
):
    workspace = assemble_workspace(
        mock_clarification_artifact,
        mock_planner_output,
        mock_assignment_batch,
        mock_evaluation_result,
        mock_validation_result,
    )

    assert workspace.plan.project_name == "TaskForge Plan"
    assert len(workspace.plan.sprints) == 2
    assert workspace.plan.sprints[0].sprint_id == "sprint-1"
    assert len(workspace.plan.sprints[0].tasks) == 2


def test_assemble_maps_assignments_to_task_assignees(
    mock_clarification_artifact,
    mock_planner_output,
    mock_assignment_batch,
    mock_evaluation_result,
    mock_validation_result,
):
    workspace = assemble_workspace(
        mock_clarification_artifact,
        mock_planner_output,
        mock_assignment_batch,
        mock_evaluation_result,
        mock_validation_result,
    )
    task = workspace.plan.sprints[0].tasks[0]

    assert task.assignee == "emp-1"
    assert task.reasoning_summary == "Strong match for the task."
    assert task.confidence_score == 0.91
    assert workspace.assignments[0].employee_id == "emp-1"


def test_assemble_maps_evaluation_to_evaluation_summary_schema(
    mock_clarification_artifact,
    mock_planner_output,
    mock_assignment_batch,
    mock_evaluation_result,
    mock_validation_result,
):
    workspace = assemble_workspace(
        mock_clarification_artifact,
        mock_planner_output,
        mock_assignment_batch,
        mock_evaluation_result,
        mock_validation_result,
    )

    assert workspace.evaluation.context_relevance == 0.8
    assert workspace.evaluation.assignment_confidence == 0.82
    assert workspace.evaluation.retrieval_precision == 0.75
    assert workspace.evaluation.sprint_balance == 88.0
    assert workspace.evaluation.workload_distribution == 0.7


def test_assemble_maps_validation_warnings(
    mock_clarification_artifact,
    mock_planner_output,
    mock_assignment_batch,
    mock_evaluation_result,
    mock_validation_result_with_warning,
):
    workspace = assemble_workspace(
        mock_clarification_artifact,
        mock_planner_output,
        mock_assignment_batch,
        mock_evaluation_result,
        mock_validation_result_with_warning,
    )

    assert len(workspace.warnings) == 1
    assert workspace.warnings[0].code == "LOW_CONFIDENCE_ASSIGNMENT"
    assert workspace.warnings[0].severity == "warning"


def test_assemble_maps_reasoning_events(
    mock_clarification_artifact,
    mock_planner_output,
    mock_assignment_batch,
    mock_evaluation_result,
    mock_validation_result,
):
    workspace = assemble_workspace(
        mock_clarification_artifact,
        mock_planner_output,
        mock_assignment_batch,
        mock_evaluation_result,
        mock_validation_result,
    )

    assert len(workspace.reasoning) == 1
    assert workspace.reasoning[0].event_type == "ANALYSIS"


def test_assemble_sets_status_phase_to_complete(
    mock_clarification_artifact,
    mock_planner_output,
    mock_assignment_batch,
    mock_evaluation_result,
    mock_validation_result,
):
    workspace = assemble_workspace(
        mock_clarification_artifact,
        mock_planner_output,
        mock_assignment_batch,
        mock_evaluation_result,
        mock_validation_result,
    )

    assert workspace.status.phase == "complete"


def test_assemble_sets_last_updated_timestamp(
    mock_clarification_artifact,
    mock_planner_output,
    mock_assignment_batch,
    mock_evaluation_result,
    mock_validation_result,
):
    workspace = assemble_workspace(
        mock_clarification_artifact,
        mock_planner_output,
        mock_assignment_batch,
        mock_evaluation_result,
        mock_validation_result,
    )

    assert workspace.status.last_updated.endswith("Z")
    assert workspace.metadata.created_at.endswith("Z")


def test_assemble_transcript_stored_as_dict(
    mock_clarification_artifact,
    mock_planner_output,
    mock_assignment_batch,
    mock_evaluation_result,
    mock_validation_result,
):
    workspace = assemble_workspace(
        mock_clarification_artifact,
        mock_planner_output,
        mock_assignment_batch,
        mock_evaluation_result,
        mock_validation_result,
    )

    assert workspace.transcript == {"text": "Build TaskForge Phase 2."}
