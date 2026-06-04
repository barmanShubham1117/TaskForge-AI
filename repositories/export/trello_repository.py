from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

from integrations.trello import TrelloClient, TrelloClientError
from models.export import (
    ExportBoardPlan,
    ExportBoardResult,
    ExportCardPlan,
    ExportCardResult,
    ExportCredentialValidationResult,
    ExportCredentials,
    ExportError,
    ExportFailurePolicy,
    ExportListPlan,
    ExportListResult,
    ExportOptions,
    ExportProvider,
    ExportProviderCapabilities,
    ExportResult,
    ExportStatus,
    ExportSummary,
    TrelloCredentials,
    TrelloExportOptions,
)
from repositories.export.base import ExportEventSink
from services.export.time import utc_now
from utils.logger import get_logger

logger = get_logger(__name__)


class TrelloExportRepository:
    provider = ExportProvider.TRELLO

    def __init__(
        self,
        client: TrelloClient | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._client = client or TrelloClient()
        self._sleep = sleep

    def capabilities(self) -> ExportProviderCapabilities:
        return ExportProviderCapabilities(provider=self.provider)

    def validate_credentials(
        self,
        credentials: ExportCredentials,
    ) -> ExportCredentialValidationResult:
        trello_credentials = self._trello_credentials(credentials)
        try:
            payload = self._client.validate_credentials(trello_credentials)
        except TrelloClientError as error:
            return ExportCredentialValidationResult(
                valid=False,
                provider=self.provider,
                errors=[
                    ExportError(
                        code=error.code,
                        message=error.message,
                        recoverable=error.retryable or error.code == "TRELLO_AUTH_FAILED",
                    )
                ],
            )
        return ExportCredentialValidationResult(
            valid=True,
            provider=self.provider,
            account_name=str(payload.get("username") or payload.get("fullName") or ""),
        )

    def export_board(
        self,
        plan: ExportBoardPlan,
        credentials: ExportCredentials,
        options: ExportOptions,
        event_sink: ExportEventSink | None = None,
        export_id: str | None = None,
    ) -> ExportResult:
        trello_credentials = self._trello_credentials(credentials)
        trello_options = self._trello_options(options)
        export_id = export_id or f"exp-{plan.workspace_id}-{utc_now().replace(':', '').replace('-', '')}"
        started_at = utc_now()
        errors: list[ExportError] = []
        lists: list[ExportListResult] = []
        cards: list[ExportCardResult] = []
        failed_cards = 0
        board_result: ExportBoardResult | None = None

        try:
            _emit(event_sink, "export.board.creating", {"export_id": export_id, "name": plan.name}, plan.workspace_id)
            board_payload = self._retry(
                lambda: self._client.create_board(trello_credentials, plan.name, plan.description),
                "TRELLO_BOARD_CREATE_FAILED",
            )
            board_result = ExportBoardResult(
                id=str(board_payload.get("id", "")),
                name=str(board_payload.get("name") or plan.name),
                url=board_payload.get("url"),
            )
            _emit(
                event_sink,
                "export.board.created",
                {"export_id": export_id, "board": board_result.model_dump(mode="json")},
                plan.workspace_id,
            )
        except TrelloClientError as error:
            return _failed_result(export_id, self.provider, started_at, "failed", _export_error(error, "TRELLO_BOARD_CREATE_FAILED"))

        label_ids = self._create_priority_labels(
            trello_credentials,
            board_result.id,
            trello_options,
            event_sink,
            plan.workspace_id,
            export_id,
        )

        for list_index, list_plan in enumerate(plan.lists, start=1):
            try:
                _emit(
                    event_sink,
                    "export.list.creating",
                    {"export_id": export_id, "sprint_id": list_plan.sprint_id, "name": list_plan.name},
                    plan.workspace_id,
                )
                list_payload = self._retry(
                    lambda list_index=list_index, list_plan=list_plan: self._client.create_list(
                        trello_credentials,
                        board_result.id,
                        list_plan.name,
                        list_index,
                    ),
                    "TRELLO_LIST_CREATE_FAILED",
                )
                list_result = ExportListResult(
                    sprint_id=list_plan.sprint_id,
                    external_list_id=str(list_payload.get("id", "")),
                    name=str(list_payload.get("name") or list_plan.name),
                )
                lists.append(list_result)
                _emit(
                    event_sink,
                    "export.list.created",
                    {
                        "export_id": export_id,
                        "sprint_id": list_result.sprint_id,
                        "trello_list_id": list_result.external_list_id,
                        "name": list_result.name,
                    },
                    plan.workspace_id,
                )
            except TrelloClientError as error:
                failed_cards += len(list_plan.cards)
                errors.append(_export_error(error, "TRELLO_LIST_CREATE_FAILED", {"sprint_id": list_plan.sprint_id}))
                if trello_options.failure_policy == ExportFailurePolicy.FAIL_FAST:
                    break
                continue

            created, failed = self._create_cards(
                trello_credentials,
                list_result,
                list_plan,
                label_ids,
                trello_options,
                event_sink,
                plan.workspace_id,
                export_id,
            )
            cards.extend(created)
            failed_cards += len(failed)
            errors.extend(failed)
            if failed and trello_options.failure_policy == ExportFailurePolicy.FAIL_FAST:
                break

        tasks_total = sum(len(list_plan.cards) for list_plan in plan.lists)
        status = ExportStatus.COMPLETED if not errors else ExportStatus.PARTIAL_SUCCESS
        if not cards and errors:
            status = ExportStatus.FAILED

        return ExportResult(
            export_id=export_id,
            provider=self.provider,
            status=status,
            board=board_result,
            lists=lists,
            cards=cards,
            summary=ExportSummary(
                sprints_total=len(plan.lists),
                sprints_exported=len(lists),
                tasks_total=tasks_total,
                cards_created=len(cards),
                cards_failed=failed_cards,
            ),
            errors=errors,
            started_at=started_at,
            completed_at=utc_now(),
        )

    def _create_cards(
        self,
        credentials: TrelloCredentials,
        list_result: ExportListResult,
        list_plan: ExportListPlan,
        label_ids: dict[str, str],
        options: TrelloExportOptions,
        event_sink: ExportEventSink | None,
        workspace_id: str,
        export_id: str,
    ) -> tuple[list[ExportCardResult], list[ExportError]]:
        cards: list[ExportCardResult] = []
        errors: list[ExportError] = []

        for card_index, card_plan in enumerate(list_plan.cards, start=1):
            try:
                _emit(
                    event_sink,
                    "export.card.creating",
                    {
                        "export_id": export_id,
                        "task_id": card_plan.task_id,
                        "sprint_id": card_plan.sprint_id,
                    },
                    workspace_id,
                )
                card_payload = self._retry(
                    lambda card_plan=card_plan, card_index=card_index: self._client.create_card(
                        credentials,
                        list_result.external_list_id,
                        card_plan.title,
                        card_plan.description,
                        self._label_ids_for_card(card_plan, label_ids),
                        card_index,
                    ),
                    "TRELLO_CARD_CREATE_FAILED",
                )
                card_result = ExportCardResult(
                    task_id=card_plan.task_id,
                    sprint_id=card_plan.sprint_id,
                    external_card_id=str(card_payload.get("id", "")),
                    url=card_payload.get("url"),
                )
                cards.append(card_result)
                _emit(
                    event_sink,
                    "export.card.created",
                    {
                        "export_id": export_id,
                        "task_id": card_result.task_id,
                        "sprint_id": card_result.sprint_id,
                        "trello_card_id": card_result.external_card_id,
                        "url": card_result.url,
                    },
                    workspace_id,
                )
            except TrelloClientError as error:
                export_error = _export_error(
                    error,
                    "TRELLO_CARD_CREATE_FAILED",
                    {"task_id": card_plan.task_id, "sprint_id": card_plan.sprint_id},
                )
                errors.append(export_error)
                _emit(
                    event_sink,
                    "export.card.failed",
                    {"export_id": export_id, "error": export_error.model_dump(mode="json")},
                    workspace_id,
                )
                if options.failure_policy == ExportFailurePolicy.FAIL_FAST:
                    break
        return cards, errors

    def _create_priority_labels(
        self,
        credentials: TrelloCredentials,
        board_id: str,
        options: TrelloExportOptions,
        event_sink: ExportEventSink | None,
        workspace_id: str,
        export_id: str,
    ) -> dict[str, str]:
        if options.card_label_strategy != "priority":
            return {}

        label_colors = {
            "critical": "red",
            "high": "orange",
            "medium": "yellow",
            "low": "green",
        }
        label_ids: dict[str, str] = {}
        for name, color in label_colors.items():
            try:
                payload = self._retry(
                    lambda name=name, color=color: self._client.create_label(credentials, board_id, name, color),
                    "TRELLO_LABEL_CREATE_FAILED",
                )
                label_ids[name] = str(payload.get("id", ""))
            except TrelloClientError as error:
                logger.warning("Trello label creation failed safely: %s", error.code)
                _emit(
                    event_sink,
                    "export.progress",
                    {
                        "export_id": export_id,
                        "stage": "labels",
                        "message": f"Priority label '{name}' could not be created; continuing without it.",
                    },
                    workspace_id,
                )
        return label_ids

    def _retry(self, operation: Callable[[], dict[str, Any]], fallback_code: str) -> dict[str, Any]:
        attempts = 3
        for attempt in range(1, attempts + 1):
            try:
                return operation()
            except TrelloClientError as error:
                if not error.retryable or attempt >= attempts:
                    if error.code == "TRELLO_REQUEST_FAILED":
                        error.code = fallback_code
                    raise
                self._sleep(0.5 * (2 ** (attempt - 1)))
        return {}

    def _label_ids_for_card(self, card: ExportCardPlan, label_ids: dict[str, str]) -> list[str]:
        return [label_ids[label] for label in card.labels if label in label_ids and label_ids[label]]

    def _trello_credentials(self, credentials: ExportCredentials) -> TrelloCredentials:
        if not isinstance(credentials, TrelloCredentials):
            raise TypeError("Trello export requires TrelloCredentials.")
        return credentials

    def _trello_options(self, options: ExportOptions) -> TrelloExportOptions:
        if not isinstance(options, TrelloExportOptions):
            raise TypeError("Trello export requires TrelloExportOptions.")
        return options


def _failed_result(
    export_id: str,
    provider: ExportProvider,
    started_at: str,
    status: str,
    error: ExportError,
) -> ExportResult:
    return ExportResult(
        export_id=export_id,
        provider=provider,
        status=ExportStatus(status),
        summary=ExportSummary(),
        errors=[error],
        started_at=started_at,
        completed_at=utc_now(),
    )


def _export_error(
    error: TrelloClientError,
    fallback_code: str,
    target: dict[str, Any] | None = None,
) -> ExportError:
    return ExportError(
        code=error.code if error.code != "TRELLO_REQUEST_FAILED" else fallback_code,
        message=error.message,
        target=target or {},
        recoverable=error.retryable or error.code in {"TRELLO_AUTH_FAILED", "TRELLO_RATE_LIMITED"},
    )


def _emit(
    event_sink: ExportEventSink | None,
    event: str,
    payload: dict[str, Any],
    workspace_id: str | None,
) -> None:
    if event_sink is not None:
        event_sink(event, payload, workspace_id)
