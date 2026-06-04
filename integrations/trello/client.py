from __future__ import annotations

from typing import Any

import httpx

from integrations.trello.errors import TrelloClientError
from models.export import TrelloCredentials


class TrelloClient:
    def __init__(
        self,
        base_url: str = "https://api.trello.com/1",
        timeout: float = 20.0,
        client: httpx.Client | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._client = client or httpx.Client(timeout=timeout)

    def validate_credentials(self, credentials: TrelloCredentials) -> dict[str, Any]:
        return self._request("GET", "/members/me", credentials)

    def create_board(
        self,
        credentials: TrelloCredentials,
        name: str,
        description: str,
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/boards",
            credentials,
            data={
                "name": name,
                "desc": description,
                "defaultLists": "false",
            },
        )

    def create_list(
        self,
        credentials: TrelloCredentials,
        board_id: str,
        name: str,
        position: int,
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/lists",
            credentials,
            data={"idBoard": board_id, "name": name, "pos": position},
        )

    def create_label(
        self,
        credentials: TrelloCredentials,
        board_id: str,
        name: str,
        color: str | None,
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/labels",
            credentials,
            data={"idBoard": board_id, "name": name, "color": color or "blue"},
        )

    def create_card(
        self,
        credentials: TrelloCredentials,
        list_id: str,
        name: str,
        description: str,
        label_ids: list[str] | None = None,
        position: int | str = "bottom",
    ) -> dict[str, Any]:
        data: dict[str, Any] = {
            "idList": list_id,
            "name": name,
            "desc": description,
            "pos": position,
        }
        if label_ids:
            data["idLabels"] = ",".join(label_ids)
        return self._request("POST", "/cards", credentials, data=data)

    def _request(
        self,
        method: str,
        path: str,
        credentials: TrelloCredentials,
        data: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        params = {
            "key": credentials.api_key.get_secret_value(),
            "token": credentials.token.get_secret_value(),
        }
        try:
            response = self._client.request(
                method,
                f"{self._base_url}{path}",
                params=params,
                data=data,
                timeout=self._timeout,
            )
        except httpx.TimeoutException as error:
            raise TrelloClientError(
                code="TRELLO_NETWORK_ERROR",
                message="Trello request timed out.",
                retryable=True,
            ) from error
        except httpx.HTTPError as error:
            raise TrelloClientError(
                code="TRELLO_NETWORK_ERROR",
                message="Trello network request failed.",
                retryable=True,
            ) from error

        if response.status_code in {401, 403}:
            raise TrelloClientError(
                code="TRELLO_AUTH_FAILED",
                message="Trello rejected the provided API key or token.",
                status_code=response.status_code,
                retryable=False,
            )
        if response.status_code == 429:
            raise TrelloClientError(
                code="TRELLO_RATE_LIMITED",
                message="Trello rate-limited the export request.",
                status_code=response.status_code,
                retryable=True,
            )
        if 500 <= response.status_code <= 599 or response.status_code == 408:
            raise TrelloClientError(
                code="TRELLO_NETWORK_ERROR",
                message="Trello returned a retryable service error.",
                status_code=response.status_code,
                retryable=True,
            )
        if response.status_code >= 400:
            raise TrelloClientError(
                code="TRELLO_REQUEST_FAILED",
                message="Trello rejected the export request.",
                status_code=response.status_code,
                retryable=False,
            )

        try:
            payload = response.json()
        except ValueError as error:
            raise TrelloClientError(
                code="TRELLO_RESPONSE_INVALID",
                message="Trello returned an invalid JSON response.",
                status_code=response.status_code,
                retryable=False,
            ) from error

        return payload if isinstance(payload, dict) else {}
