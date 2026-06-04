from __future__ import annotations

from models.repair import (
    ApplyRepairRequest,
    ApplyRepairResponse,
    ListRepairCandidatesResponse,
    RepairError,
)
from models.workspace.workspace_state_schema import WorkspaceStateSchema
from services.evaluation.evaluation_service import EvaluationService
from services.repair.candidate_detector import RepairCandidateDetector
from services.repair.repair_engine import RepairEngine, RepairExecutionError
from services.repair.repair_validator import RepairValidationError, RepairValidator
from services.repair.workspace_adapters import (
    build_evaluation_input,
    build_validation_input,
    evaluation_summary_schema,
    warning_schemas,
)
from services.validation.validation_engine import ValidationEngine
from services.workspace.retrieval_service import WorkspaceRetrievalService
from services.workspace.storage_service import WorkspaceStorageService
from utils.logger import get_logger

logger = get_logger(__name__)


class RepairPipeline:
    def __init__(
        self,
        retrieval_service: WorkspaceRetrievalService,
        storage_service: WorkspaceStorageService,
        candidate_detector: RepairCandidateDetector | None = None,
        repair_validator: RepairValidator | None = None,
        repair_engine: RepairEngine | None = None,
        evaluation_service: EvaluationService | None = None,
        validation_engine: ValidationEngine | None = None,
    ) -> None:
        self._retrieval_service = retrieval_service
        self._storage_service = storage_service
        self._candidate_detector = candidate_detector or RepairCandidateDetector()
        self._repair_validator = repair_validator or RepairValidator()
        self._repair_engine = repair_engine or RepairEngine()
        self._evaluation_service = evaluation_service or EvaluationService()
        self._validation_engine = validation_engine or ValidationEngine()

    def list_candidates(self, workspace_id: str) -> ListRepairCandidatesResponse:
        state = self._load_workspace(workspace_id)
        if state is None:
            return ListRepairCandidatesResponse(
                success=False,
                workspace_id=workspace_id,
                errors=[
                    RepairError(
                        code="WORKSPACE_NOT_FOUND",
                        message="Workspace not found.",
                    )
                ],
                metadata={"repair_count": 0},
            )

        repairs = self._candidate_detector.detect(state)
        return ListRepairCandidatesResponse(
            success=True,
            workspace_id=workspace_id,
            repairs=repairs,
            metadata={
                "evaluation_refreshed": False,
                "validation_refreshed": False,
                "repair_count": len(repairs),
            },
        )

    def apply_repair(
        self,
        workspace_id: str,
        request: ApplyRepairRequest,
    ) -> ApplyRepairResponse:
        state = self._load_workspace(workspace_id)
        if state is None:
            return _failure("WORKSPACE_NOT_FOUND", "Workspace not found.", "failed")

        try:
            self._repair_validator.validate(state, request)
        except RepairValidationError as error:
            logger.warning("Repair validation failed - code=%s message=%s", error.code, error.message)
            return _failure(error.code, error.message, "failed")

        try:
            updated, action = self._repair_engine.apply(state, request)
        except RepairExecutionError as error:
            logger.warning("Repair execution failed - code=%s message=%s", error.code, error.message)
            status = "no_safe_change" if error.code == "REPAIR_NO_SAFE_CHANGE" else "failed"
            return _failure(error.code, error.message, status)

        refreshed = self._refresh_evaluation_and_warnings(updated)
        self._storage_service.update_workspace(refreshed)
        return ApplyRepairResponse(
            success=True,
            workspace=refreshed,
            repair_action=action,
            metadata={
                "repair_status": "applied",
                "evaluation_refreshed": True,
                "validation_refreshed": True,
            },
        )

    def _load_workspace(self, workspace_id: str) -> WorkspaceStateSchema | None:
        return self._retrieval_service.get_workspace(workspace_id)

    def _refresh_evaluation_and_warnings(
        self,
        state: WorkspaceStateSchema,
    ) -> WorkspaceStateSchema:
        evaluation_result = self._evaluation_service.evaluate(build_evaluation_input(state))
        validation_result = self._validation_engine.validate(
            build_validation_input(state, evaluation_result)
        )
        refreshed = state.model_copy(deep=True)
        refreshed.evaluation = evaluation_summary_schema(evaluation_result)
        refreshed.warnings = warning_schemas(validation_result.warnings)
        per_task_scores = evaluation_result.assignment_confidence.per_task_scores
        for sprint in refreshed.plan.sprints:
            for task in sprint.tasks:
                if task.task_id in per_task_scores:
                    task.confidence_score = per_task_scores[task.task_id]
        return refreshed


def _failure(code: str, message: str, status: str) -> ApplyRepairResponse:
    return ApplyRepairResponse(
        success=False,
        errors=[RepairError(code=code, message=message)],
        metadata={"repair_status": status},
    )
