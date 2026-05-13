import logging
import re

import requests
from typing import Any, Dict, List, Optional


logger = logging.getLogger(__name__)


class TrelloService:
    def __init__(self, api_key: str, api_token: str, base_url: str = "https://api.trello.com/1") -> None:
        self.api_key = api_key
        self.api_token = api_token
        self.base_url = base_url.rstrip("/")

    def _auth_params(self) -> Dict[str, str]:
        return {
            "key": self.api_key,
            "token": self.api_token,
        }

    def get_board(self, board_id: str) -> Dict[str, Any]:
        response = requests.get(
            f"{self.base_url}/boards/{board_id}",
            params=self._auth_params(),
            timeout=30,
        )
        if response.status_code == 404:
            raise ValueError("Trello board ID was not found.")
        response.raise_for_status()
        return response.json()

    def get_lists(self, board_id: str) -> List[Dict[str, Any]]:
        response = requests.get(
            f"{self.base_url}/boards/{board_id}/lists",
            params=self._auth_params(),
            timeout=30,
        )
        if response.status_code == 404:
            raise ValueError("Trello board ID was not found.")
        response.raise_for_status()
        return response.json()

    def get_list(self, list_id: str) -> Dict[str, Any]:
        response = requests.get(
            f"{self.base_url}/lists/{list_id}",
            params=self._auth_params(),
            timeout=30,
        )
        if response.status_code == 404:
            raise ValueError("Trello list ID was not found.")
        response.raise_for_status()
        return response.json()

    def _normalize_id_list(self, ids: List[str]) -> str:
        return ",".join(str(item).strip() for item in ids if item is not None and str(item).strip())

    def _is_trello_id(self, value: str) -> bool:
        return bool(re.fullmatch(r"[0-9a-fA-F]{24}", value))

    def _filter_valid_label_ids(self, labels: List[str]) -> Optional[List[str]]:
        valid_labels = [label for label in labels if isinstance(label, str) and self._is_trello_id(label)]
        if len(valid_labels) != len(labels):
            logger.debug("Ignoring non-Trello label values for idLabels: %s", labels)
        return valid_labels if valid_labels else None

    def validate_board_list(self, board_id: str, list_id: str) -> None:
        lists = self.get_lists(board_id)
        if not any(item.get("id") == list_id for item in lists):
            raise ValueError("The provided Trello list ID does not belong to the provided board.")

    def create_card(
        self,
        list_id: str,
        name: str,
        desc: str,
        due: Optional[str] = None,
        labels: Optional[List[str]] = None,
        members: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "idList": list_id,
            "name": name,
            "desc": desc,
        }
        if due:
            payload["due"] = due

        if labels:
            valid_labels = self._filter_valid_label_ids(labels)
            if valid_labels:
                payload["idLabels"] = self._normalize_id_list(valid_labels)

        if members:
            payload["idMembers"] = self._normalize_id_list(members)

        response = requests.post(
            f"{self.base_url}/cards",
            params=self._auth_params(),
            data=payload,
            timeout=30,
        )
        try:
            response.raise_for_status()
        except requests.exceptions.HTTPError as exc:
            raise RuntimeError(
                f"Trello card creation failed ({response.status_code}): {response.text}"
            ) from exc

        return response.json()

    def export_sprint_to_trello(
        self,
        sprint_plan: Dict[str, Any],
        list_id: str,
        card_prefix: Optional[str] = None,
        default_due_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        sprints = sprint_plan.get("sprints", [])
        if not isinstance(sprints, list) or not sprints:
            raise ValueError("Sprint plan must contain at least one sprint with tasks.")

        cards: List[Dict[str, Any]] = []
        failures: List[Dict[str, Any]] = []

        for sprint in sprints:
            sprint_name = sprint.get("sprint_name", "Sprint")
            tasks = sprint.get("tasks", [])
            for task in tasks:
                task_title = task.get("title", "Untitled Task")
                task_id = task.get("id", task_title)
                card_name = f"{card_prefix.strip()} {task_title}".strip() if card_prefix else task_title

                description_lines = [
                    f"Sprint: {sprint_name}",
                    f"Task ID: {task_id}",
                    f"Assigned to: {task.get('assignee') or 'Unassigned'}",
                    f"Priority: {task.get('priority', 'N/A')}",
                    f"Status: {task.get('status', 'N/A')}",
                    f"Story Points: {task.get('story_points', 'N/A')}",
                    "",
                    task.get("description", ""),
                ]

                tags = task.get("tags", [])
                if tags:
                    description_lines.append("")
                    description_lines.append(f"Tags: {', '.join(tags)}")

                description = "\n".join(line for line in description_lines if line is not None)
                due_date = task.get("due_date") or default_due_date

                task_labels = task.get("tags")
                if isinstance(task_labels, list) and all(isinstance(label, str) for label in task_labels):
                    trello_labels = task_labels
                else:
                    trello_labels = None

                try:
                    card = self.create_card(
                        list_id=list_id,
                        name=card_name,
                        desc=description,
                        due=due_date,
                        labels=trello_labels,
                    )
                    cards.append(
                        {
                            "task_id": task_id,
                            "card_id": card.get("id"),
                            "url": card.get("shortUrl") or card.get("url"),
                        }
                    )
                except Exception as exc:
                    failures.append(
                        {
                            "task_id": task_id,
                            "error": str(exc),
                        }
                    )

        return {
            "exported": len(cards),
            "failed": len(failures),
            "cards": cards,
            "errors": failures,
        }
