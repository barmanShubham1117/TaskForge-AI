from __future__ import annotations

from models.api.export import (
    ApiErrorResponse,
    ExportApiResponse,
    ExportHistoryApiResponse,
    ExportValidationApiResponse,
    TrelloExportRequest,
    TrelloExportValidateRequest,
)
from models.export import (
    ExportError,
    ExportHistoryRecord,
    ExportMode,
    ExportResult,
    ExportStatus,
)
from models.workspace.workspace_state_schema import WorkspaceStateSchema
from repositories.export import ExportRepositoryError, ExportRepositoryRegistry
from repositories.export.base import ExportEventSink
from services.export.mapper import ExportMapper
from services.export.time import utc_now
from services.export.validation import ExportValidationService
from services.workspace.repository import WorkspacePersistenceError
from services.workspace.retrieval_service import WorkspaceRetrievalService
from services.workspace.storage_service import WorkspaceStorageService
from utils.logger import get_logger

logger = get_logger(__name__)


class ExportPipeline:
    def __init__(
        self,
        retrieval_service: WorkspaceRetrievalService,
        storage_service: WorkspaceStorageService,
        repository_registry: ExportRepositoryRegistry,
        validation_service: ExportValidationService | None = None,
        mapper: ExportMapper | None = None,
    ) -> None:
        self._retrieval_service = retrieval_service
        self._storage_service = storage_service
        self._repository_registry = repository_registry
        self._validation_service = validation_service or ExportValidationService()
        self._mapper = mapper or ExportMapper()

    def validate_trello(
        self,
        workspace_id: str,
        request: TrelloExportValidateRequest,
    ) -> ExportValidationApiResponse:
        state = self._load_workspace(workspace_id)
        if state is None:
            return _validation_failure("WORKSPACE_NOT_FOUND", "Workspace not found.")

        validation = self._validation_service.validate(state)
        credential_result = None
        if request.validate_credentials:
            if request.credentials is None:
                return _validation_failure(
                    "EXPORT_REQUEST_INVALID",
                    "Trello credentials are required for credential validation.",
                )
            try:
                repository = self._repository_registry.get(request.provider)
                credential_result = repository.validate_credentials(request.credentials)
            except ExportRepositoryError as error:
                return _validation_failure(error.code, error.message)

            if not credential_result.valid:
                return ExportValidationApiResponse(
                    success=False,
                    data=None,
                    warnings=[warning.model_dump(mode="json") for warning in validation.warnings],
                    errors=[_api_error(error) for error in credential_result.errors],
                    metadata={"trello_resources_created": False, "credentials_persisted": False},
                )

        ready = validation.ready and (credential_result is None or credential_result.valid)
        return ExportValidationApiResponse(
            success=ready,
            data={
                "workspace_id": workspace_id,
                "provider": request.provider.value,
                "ready": ready,
                "preview": validation.preview,
                "checks": [check.model_dump(mode="json") for check in validation.checks],
            },
            warnings=[warning.model_dump(mode="json") for warning in validation.warnings],
            errors=[_api_error(error) for error in validation.errors],
            metadata={"trello_resources_created": False, "credentials_persisted": False},
        )

    def export_trello(
        self,
        workspace_id: str,
        request: TrelloExportRequest,
        event_sink: ExportEventSink | None = None,
    ) -> ExportApiResponse:
        export_id = _export_id(workspace_id)
        _emit(
            event_sink,
            "export.started",
            {
                "export_id": export_id,
                "provider": request.provider.value,
                "mode": request.mode.value,
                "stage": "initializing",
            },
            workspace_id,
        )

        state = self._load_workspace(workspace_id)
        if state is None:
            return self._terminal_failure(
                export_id,
                workspace_id,
                event_sink,
                "WORKSPACE_NOT_FOUND",
                "Workspace not found.",
                "loading",
            )

        if request.mode == ExportMode.APPEND_TO_EXISTING_BOARD:
            return self._terminal_failure(
                export_id,
                workspace_id,
                event_sink,
                "EXPORT_MODE_UNSUPPORTED",
                "Appending to an existing board is not supported yet.",
                "validation",
            )

        validation = self._validation_service.validate(state)
        if not validation.ready:
            _emit(
                event_sink,
                "export.validation.failed",
                {"export_id": export_id, "errors": [error.model_dump(mode="json") for error in validation.errors]},
                workspace_id,
            )
            return ExportApiResponse(
                success=False,
                errors=[_api_error(error) for error in validation.errors],
                warnings=[warning.model_dump(mode="json") for warning in validation.warnings],
                metadata={"export_status": "validation_failed", "credentials_persisted": False},
            )

        _emit(event_sink, "export.validation.passed", {"export_id": export_id}, workspace_id)

        try:
            repository = self._repository_registry.get(request.provider)
        except ExportRepositoryError as error:
            return self._terminal_failure(export_id, workspace_id, event_sink, error.code, error.message, "provider")

        credential_result = repository.validate_credentials(request.credentials)
        if not credential_result.valid:
            error = credential_result.errors[0] if credential_result.errors else ExportError(
                code="TRELLO_AUTH_FAILED",
                message="Trello credentials could not be validated.",
            )
            return self._terminal_failure(
                export_id,
                workspace_id,
                event_sink,
                error.code,
                error.message,
                "credential_validation",
                error.recoverable,
            )
        _emit(
            event_sink,
            "export.credentials.validated",
            {"export_id": export_id, "provider": request.provider.value},
            workspace_id,
        )

        plan = self._mapper.build_board_plan(state, request.provider, request.mode, request.options)
        if request.mode == ExportMode.DRY_RUN:
            result = _dry_run_result(export_id, plan)
        else:
            result = repository.export_board(
                plan=plan,
                credentials=request.credentials,
                options=request.options,
                event_sink=event_sink,
                export_id=export_id,
            )

        updated = self._append_history(state, request.mode, result)
        try:
            self._storage_service.update_workspace(updated)
            _emit(event_sink, "export.history.updated", {"export_id": export_id}, workspace_id)
        except WorkspacePersistenceError as error:
            logger.error("Export history persistence failed: %s", error, exc_info=True)
            result.errors.append(
                ExportError(
                    code="EXPORT_HISTORY_PERSISTENCE_FAILED",
                    message="Export completed but history could not be saved.",
                    recoverable=True,
                )
            )

        terminal_event = "export.completed" if result.status in {ExportStatus.COMPLETED, ExportStatus.PARTIAL_SUCCESS} else "export.failed"
        _emit(
            event_sink,
            terminal_event,
            {
                "export_id": result.export_id,
                "provider": result.provider.value,
                "status": result.status.value,
                "board": result.board.model_dump(mode="json") if result.board else None,
                "summary": result.summary.model_dump(mode="json"),
                "errors": [error.model_dump(mode="json") for error in result.errors],
            },
            workspace_id,
        )

        return ExportApiResponse(
            success=result.status in {ExportStatus.COMPLETED, ExportStatus.PARTIAL_SUCCESS},
            data=result,
            warnings=[warning.model_dump(mode="json") for warning in validation.warnings],
            errors=[_api_error(error) for error in result.errors],
            metadata={
                "workspace_metadata_updated": not any(error.code == "EXPORT_HISTORY_PERSISTENCE_FAILED" for error in result.errors),
                "credentials_persisted": False,
            },
        )

    def list_history(self, workspace_id: str) -> ExportHistoryApiResponse:
        state = self._load_workspace(workspace_id)
        if state is None:
            return ExportHistoryApiResponse(
                success=False,
                data=None,
                errors=[ApiErrorResponse(code="WORKSPACE_NOT_FOUND", message="Workspace not found.")],
            )
        return ExportHistoryApiResponse(
            success=True,
            data={"workspace_id": workspace_id, "exports": state.metadata.exports},
        )

    def _load_workspace(self, workspace_id: str) -> WorkspaceStateSchema | None:
        return self._retrieval_service.get_workspace(workspace_id)

    def _append_history(
        self,
        state: WorkspaceStateSchema,
        mode: ExportMode,
        result: ExportResult,
    ) -> WorkspaceStateSchema:
        updated = state.model_copy(deep=True)
        history = ExportHistoryRecord(
            export_id=result.export_id,
            provider=result.provider,
            status=result.status,
            mode=mode,
            started_at=result.started_at,
            completed_at=result.completed_at,
            board=result.board,
            summary=result.summary,
            errors=result.errors,
        )
        updated.metadata.exports.append(history.model_dump(mode="json"))
        updated.metadata.updated_at = utc_now()
        updated.status.last_updated = updated.metadata.updated_at
        return updated

    def _terminal_failure(
        self,
        export_id: str,
        workspace_id: str,
        event_sink: ExportEventSink | None,
        code: str,
        message: str,
        stage: str,
        recoverable: bool = True,
    ) -> ExportApiResponse:
        error = ExportError(code=code, message=message, recoverable=recoverable)
        _emit(
            event_sink,
            "export.failed",
            {
                "export_id": export_id,
                "provider": "trello",
                "status": "failed",
                "stage": stage,
                "errors": [error.model_dump(mode="json")],
            },
            workspace_id,
        )
        return ExportApiResponse(
            success=False,
            errors=[_api_error(error)],
            metadata={"export_status": "failed", "credentials_persisted": False},
        )


def _dry_run_result(export_id: str, plan) -> ExportResult:
    tasks_total = sum(len(list_plan.cards) for list_plan in plan.lists)
    return ExportResult(
        export_id=export_id,
        provider=plan.provider,
        status=ExportStatus.COMPLETED,
        board=None,
        summary={
            "sprints_total": len(plan.lists),
            "sprints_exported": len(plan.lists),
            "tasks_total": tasks_total,
            "cards_created": 0,
            "cards_failed": 0,
        },
        started_at=utc_now(),
        completed_at=utc_now(),
    )


def _validation_failure(code: str, message: str) -> ExportValidationApiResponse:
    return ExportValidationApiResponse(
        success=False,
        errors=[ApiErrorResponse(code=code, message=message)],
        metadata={"trello_resources_created": False, "credentials_persisted": False},
    )


def _api_error(error: ExportError) -> ApiErrorResponse:
    return ApiErrorResponse(
        code=error.code,
        message=error.message,
        target=error.target,
        recoverable=error.recoverable,
    )


def _emit(
    event_sink: ExportEventSink | None,
    event: str,
    payload: dict,
    workspace_id: str | None,
) -> None:
    if event_sink is not None:
        event_sink(event, payload, workspace_id)


def _export_id(workspace_id: str) -> str:
    safe_timestamp = utc_now().replace("-", "").replace(":", "").replace(".", "")
    return f"exp-{workspace_id}-{safe_timestamp}"
