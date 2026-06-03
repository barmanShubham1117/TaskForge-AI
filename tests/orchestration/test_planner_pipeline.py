from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from app.orchestration.planner_pipeline import (
    PipelineError,
    PipelineStageError,
    PlannerPipelineOrchestrator,
)
from app.orchestration.workspace_assembler import WorkspaceAssembler
from models.assignment import AssignmentBatchResult, AssignmentDecision, SelectionMetadata
from models.retrieval import RetrievalBatchResult
from models.sprint_model import PlannerOutput
from models.workspace.clarification import ClarificationArtifact
from models.workspace.workspace_state_schema import WorkspaceStateSchema


def make_orchestrator(
    mock_storage_service,
    mock_planner_output,
    mock_retrieval_batch,
    mock_assignment_batch,
    mock_evaluation_result,
    mock_validation_result,
) -> PlannerPipelineOrchestrator:
    orchestrator = PlannerPipelineOrchestrator.__new__(PlannerPipelineOrchestrator)
    orchestrator.llm_service = MagicMock()
    orchestrator.storage_service = mock_storage_service
    orchestrator.planner_agent = MagicMock()
    orchestrator.planner_agent.generate_plan.return_value = mock_planner_output
    orchestrator.retriever = MagicMock()
    orchestrator.retriever.retrieve_for_tasks.return_value = mock_retrieval_batch
    orchestrator.assigner = MagicMock()
    orchestrator.assigner.assign_batch.return_value = mock_assignment_batch
    orchestrator.evaluation_service = MagicMock()
    orchestrator.evaluation_service.evaluate.return_value = mock_evaluation_result
    orchestrator.validation_engine = MagicMock()
    orchestrator.validation_engine.validate.return_value = mock_validation_result
    orchestrator.assembler = WorkspaceAssembler()
    return orchestrator


def test_run_calls_modules_in_correct_sequence(
    mock_storage_service,
    mock_clarification_artifact,
    mock_planner_output,
    mock_retrieval_batch,
    mock_assignment_batch,
    mock_evaluation_result,
    mock_validation_result,
):
    sequence = []
    orchestrator = make_orchestrator(
        mock_storage_service,
        mock_planner_output,
        mock_retrieval_batch,
        mock_assignment_batch,
        mock_evaluation_result,
        mock_validation_result,
    )
    orchestrator.planner_agent.generate_plan.side_effect = lambda *_: sequence.append("planner") or mock_planner_output
    orchestrator.retriever.retrieve_for_tasks.side_effect = lambda *_: sequence.append("retrieval") or mock_retrieval_batch
    orchestrator.assigner.assign_batch.side_effect = lambda *_: sequence.append("assignment") or mock_assignment_batch
    orchestrator.evaluation_service.evaluate.side_effect = lambda *_: sequence.append("evaluation") or mock_evaluation_result
    orchestrator.validation_engine.validate.side_effect = lambda *_: sequence.append("validation") or mock_validation_result
    mock_storage_service.save_workspace.side_effect = lambda *_: sequence.append("persistence")

    with patch(
        "app.orchestration.planner_pipeline.run_clarification",
        side_effect=lambda *_: sequence.append("clarification") or mock_clarification_artifact,
    ):
        orchestrator.run("Build the workspace.")

    assert sequence == [
        "clarification",
        "planner",
        "retrieval",
        "assignment",
        "evaluation",
        "validation",
        "persistence",
    ]


def test_run_returns_workspace_state_schema(
    mock_storage_service,
    mock_clarification_artifact,
    mock_planner_output,
    mock_retrieval_batch,
    mock_assignment_batch,
    mock_evaluation_result,
    mock_validation_result,
):
    orchestrator = make_orchestrator(
        mock_storage_service,
        mock_planner_output,
        mock_retrieval_batch,
        mock_assignment_batch,
        mock_evaluation_result,
        mock_validation_result,
    )

    with patch("app.orchestration.planner_pipeline.run_clarification", return_value=mock_clarification_artifact):
        workspace = orchestrator.run("Build the workspace.")

    assert isinstance(workspace, WorkspaceStateSchema)


def test_run_persists_workspace_before_returning(
    mock_storage_service,
    mock_clarification_artifact,
    mock_planner_output,
    mock_retrieval_batch,
    mock_assignment_batch,
    mock_evaluation_result,
    mock_validation_result,
):
    events = []
    orchestrator = make_orchestrator(
        mock_storage_service,
        mock_planner_output,
        mock_retrieval_batch,
        mock_assignment_batch,
        mock_evaluation_result,
        mock_validation_result,
    )
    mock_storage_service.save_workspace.side_effect = lambda *_: events.append("saved")

    with patch("app.orchestration.planner_pipeline.run_clarification", return_value=mock_clarification_artifact):
        workspace = orchestrator.run("Build the workspace.")
        events.append("returned")

    assert events == ["saved", "returned"]
    mock_storage_service.save_workspace.assert_called_once_with(workspace)


def test_run_raises_pipeline_stage_error_on_empty_planner_output(
    mock_storage_service,
    mock_clarification_artifact,
    mock_retrieval_batch,
    mock_assignment_batch,
    mock_evaluation_result,
    mock_validation_result,
):
    empty_output = PlannerOutput()
    orchestrator = make_orchestrator(
        mock_storage_service,
        empty_output,
        mock_retrieval_batch,
        mock_assignment_batch,
        mock_evaluation_result,
        mock_validation_result,
    )

    with patch("app.orchestration.planner_pipeline.run_clarification", return_value=mock_clarification_artifact):
        with pytest.raises(PipelineStageError) as error:
            orchestrator.run("Build the workspace.")

    assert error.value.code == "PLANNER_OUTPUT_EMPTY"


def test_run_raises_pipeline_stage_error_on_total_retrieval_failure(
    mock_storage_service,
    mock_clarification_artifact,
    mock_planner_output,
    mock_assignment_batch,
    mock_evaluation_result,
    mock_validation_result,
):
    retrieval_failure = RetrievalBatchResult(
        results=[],
        total_tasks=len(mock_planner_output.tasks),
        successful_retrievals=0,
        failed_task_ids=[task.id for task in mock_planner_output.tasks],
    )
    orchestrator = make_orchestrator(
        mock_storage_service,
        mock_planner_output,
        retrieval_failure,
        mock_assignment_batch,
        mock_evaluation_result,
        mock_validation_result,
    )

    with patch("app.orchestration.planner_pipeline.run_clarification", return_value=mock_clarification_artifact):
        with pytest.raises(PipelineStageError) as error:
            orchestrator.run("Build the workspace.")

    assert error.value.code == "RETRIEVAL_TOTAL_FAILURE"


def test_run_raises_pipeline_stage_error_on_assignment_count_mismatch(
    mock_storage_service,
    mock_clarification_artifact,
    mock_planner_output,
    mock_retrieval_batch,
    mock_evaluation_result,
    mock_validation_result,
):
    assignment_mismatch = AssignmentBatchResult(assignments=[], total_tasks=4)
    orchestrator = make_orchestrator(
        mock_storage_service,
        mock_planner_output,
        mock_retrieval_batch,
        assignment_mismatch,
        mock_evaluation_result,
        mock_validation_result,
    )

    with patch("app.orchestration.planner_pipeline.run_clarification", return_value=mock_clarification_artifact):
        with pytest.raises(PipelineStageError) as error:
            orchestrator.run("Build the workspace.")

    assert error.value.code == "ASSIGNMENT_COUNT_MISMATCH"


def test_run_allows_partial_retrieval_failure_with_unassigned_fallback(
    mock_storage_service,
    mock_clarification_artifact,
    mock_planner_output,
    mock_retrieval_batch,
    mock_evaluation_result,
    mock_validation_result,
):
    partial_retrieval = RetrievalBatchResult(
        results=mock_retrieval_batch.results[:-1],
        total_tasks=len(mock_planner_output.tasks),
        successful_retrievals=len(mock_retrieval_batch.results) - 1,
        failed_task_ids=[mock_planner_output.tasks[-1].id],
    )
    orchestrator = make_orchestrator(
        mock_storage_service,
        mock_planner_output,
        partial_retrieval,
        AssignmentBatchResult(),
        mock_evaluation_result,
        mock_validation_result,
    )

    def assign_all(retrieval_results):
        return AssignmentBatchResult(
            assignments=[
                AssignmentDecision(
                    task_id=result.task_id,
                    assignee="emp-1" if result.candidates else "UNASSIGNED",
                    reasoning_summary="Assigned from test retrieval results.",
                    selection_metadata=SelectionMetadata(
                        selection_method="deterministic" if result.candidates else "fallback",
                        candidates_evaluated=len(result.candidates),
                        top_candidate_score=0.9 if result.candidates else 0.0,
                        score_margin=None,
                        llm_used=False,
                    ),
                )
                for result in retrieval_results
            ],
            total_tasks=len(retrieval_results),
            successful_assignments=len(retrieval_results),
            failed_task_ids=[],
        )

    orchestrator.assigner.assign_batch.side_effect = assign_all

    with patch("app.orchestration.planner_pipeline.run_clarification", return_value=mock_clarification_artifact):
        workspace = orchestrator.run("Build the workspace.")

    assert len(orchestrator.assigner.assign_batch.call_args.args[0]) == len(mock_planner_output.tasks)
    assert workspace.assignments[-1].employee_id == "UNASSIGNED"


def test_run_collects_six_reasoning_events(
    mock_storage_service,
    mock_clarification_artifact,
    mock_planner_output,
    mock_retrieval_batch,
    mock_assignment_batch,
    mock_evaluation_result,
    mock_validation_result,
):
    orchestrator = make_orchestrator(
        mock_storage_service,
        mock_planner_output,
        mock_retrieval_batch,
        mock_assignment_batch,
        mock_evaluation_result,
        mock_validation_result,
    )

    with patch("app.orchestration.planner_pipeline.run_clarification", return_value=mock_clarification_artifact):
        workspace = orchestrator.run("Build the workspace.")

    assert [event.event_type for event in workspace.reasoning] == [
        "ANALYSIS",
        "PLANNING",
        "RETRIEVAL",
        "ASSIGNMENT",
        "EVALUATION",
        "VALIDATION",
    ]


def test_run_workspace_id_is_consistent_throughout(
    mock_storage_service,
    mock_clarification_artifact,
    mock_planner_output,
    mock_retrieval_batch,
    mock_assignment_batch,
    mock_evaluation_result,
    mock_validation_result,
):
    orchestrator = make_orchestrator(
        mock_storage_service,
        mock_planner_output,
        mock_retrieval_batch,
        mock_assignment_batch,
        mock_evaluation_result,
        mock_validation_result,
    )

    with patch("app.orchestration.planner_pipeline.uuid4", return_value="workspace-fixed"):
        with patch("app.orchestration.planner_pipeline.run_clarification", return_value=mock_clarification_artifact):
            workspace = orchestrator.run("Build the workspace.")

    assert workspace.workspace_id == "workspace-fixed"
    assert workspace.metadata.workspace_id == "workspace-fixed"


def test_clarification_failure_does_not_block_pipeline(
    mock_storage_service,
    mock_planner_output,
    mock_retrieval_batch,
    mock_assignment_batch,
    mock_evaluation_result,
    mock_validation_result,
):
    orchestrator = make_orchestrator(
        mock_storage_service,
        mock_planner_output,
        mock_retrieval_batch,
        mock_assignment_batch,
        mock_evaluation_result,
        mock_validation_result,
    )

    with patch("app.orchestration.planner_pipeline.run_clarification", side_effect=ValueError("boom")):
        workspace = orchestrator.run("Build the workspace.")

    assert workspace.metadata.clarification == {
        "missing_fields": [],
        "questions": [],
        "has_gaps": False,
    }
    orchestrator.planner_agent.generate_plan.assert_called_once()
    assert isinstance(orchestrator.planner_agent.generate_plan.call_args.args[1], ClarificationArtifact)


def test_module_unexpected_exception_raises_pipeline_error(
    mock_storage_service,
    mock_clarification_artifact,
    mock_planner_output,
    mock_retrieval_batch,
    mock_assignment_batch,
    mock_evaluation_result,
    mock_validation_result,
):
    orchestrator = make_orchestrator(
        mock_storage_service,
        mock_planner_output,
        mock_retrieval_batch,
        mock_assignment_batch,
        mock_evaluation_result,
        mock_validation_result,
    )
    orchestrator.planner_agent.generate_plan.side_effect = RuntimeError("llm failed")

    with patch("app.orchestration.planner_pipeline.run_clarification", return_value=mock_clarification_artifact):
        with pytest.raises(PipelineError) as error:
            orchestrator.run("Build the workspace.")

    assert error.value.code == "PIPELINE_UNEXPECTED_ERROR"
    assert error.value.stage == "planner"


def test_run_emits_streaming_events_on_success(
    mock_storage_service,
    mock_clarification_artifact,
    mock_planner_output,
    mock_retrieval_batch,
    mock_assignment_batch,
    mock_evaluation_result,
    mock_validation_result,
):
    events = []
    orchestrator = make_orchestrator(
        mock_storage_service,
        mock_planner_output,
        mock_retrieval_batch,
        mock_assignment_batch,
        mock_evaluation_result,
        mock_validation_result,
    )

    with patch("app.orchestration.planner_pipeline.run_clarification", return_value=mock_clarification_artifact):
        orchestrator.run(
            "Build the workspace.",
            event_sink=lambda event, payload, workspace_id: events.append(
                {
                    "event": event,
                    "payload": payload,
                    "workspace_id": workspace_id,
                }
            ),
        )

    event_names = [event["event"] for event in events]
    assert event_names[0] == "workflow.started"
    assert event_names.count("stage.started") == 8
    assert event_names.count("stage.completed") == 8
    assert "checkpoint.passed" in event_names
    assert event_names.count("reasoning.generated") == 6
    assert "workspace.assembled" in event_names
    assert "workspace.persisted" in event_names
    assert "workspace.updated" in event_names
    assert event_names[-1] == "workflow.completed"


def test_run_emits_checkpoint_failed_on_empty_planner_output(
    mock_storage_service,
    mock_clarification_artifact,
    mock_retrieval_batch,
    mock_assignment_batch,
    mock_evaluation_result,
    mock_validation_result,
):
    events = []
    orchestrator = make_orchestrator(
        mock_storage_service,
        PlannerOutput(),
        mock_retrieval_batch,
        mock_assignment_batch,
        mock_evaluation_result,
        mock_validation_result,
    )

    with patch("app.orchestration.planner_pipeline.run_clarification", return_value=mock_clarification_artifact):
        with pytest.raises(PipelineStageError):
            orchestrator.run(
                "Build the workspace.",
                event_sink=lambda event, payload, workspace_id: events.append(
                    {
                        "event": event,
                        "payload": payload,
                        "workspace_id": workspace_id,
                    }
                ),
            )

    assert events[-2]["event"] == "checkpoint.failed"
    assert events[-2]["payload"]["code"] == "PLANNER_OUTPUT_EMPTY"
    assert events[-1]["event"] == "workflow.failed"
