from __future__ import annotations

from typing import Any, Callable, Dict, List

from rag.retrieval.query_builder import extract_profile_terms

EmployeeProvider = Callable[[], List[Dict[str, Any]]]

QA_TERMS = {"qa", "test", "testing", "test automation", "playwright", "selenium", "cypress"}


class AssignmentRepairService:
    def __init__(self, employee_provider: EmployeeProvider | None = None) -> None:
        self._employee_provider = employee_provider or _empty_employee_provider

    def choose_best_assignee(
        self,
        title: str,
        description: str,
        require_qa: bool = False,
        current_assignee: str | None = None,
    ) -> tuple[str | None, float, str]:
        employees = self._employee_provider()
        required_terms = set(extract_profile_terms(" ".join([title, description])))
        best_employee_id: str | None = None
        best_score = 0.0
        best_reason = ""

        for employee in employees:
            employee_id = str(employee.get("id") or employee.get("employee_id") or "").strip()
            if not employee_id:
                continue
            if current_assignee and employee_id == current_assignee:
                continue
            profile_text = _employee_profile_text(employee)
            profile_terms = set(extract_profile_terms(profile_text))
            if require_qa and not (profile_terms & QA_TERMS):
                continue
            score = _profile_score(required_terms, profile_terms, profile_text, require_qa)
            if score > best_score:
                best_employee_id = employee_id
                best_score = score
                best_reason = _reason(employee, score, require_qa)

        if best_employee_id is None or best_score < 0.35:
            return None, 0.0, ""
        return best_employee_id, best_score, best_reason


def _empty_employee_provider() -> List[Dict[str, Any]]:
    return []


def _employee_profile_text(employee: dict[str, Any]) -> str:
    metadata = employee.get("metadata") if isinstance(employee.get("metadata"), dict) else {}
    parts = [
        str(employee.get("document", "")),
        str(employee.get("name", "")),
        str(employee.get("role", "")),
        str(employee.get("skills", "")),
        str(metadata.get("name", "")),
        str(metadata.get("role", "")),
        str(metadata.get("skills", "")),
        str(metadata.get("additional_info", "")),
    ]
    return " ".join(parts)


def _profile_score(
    required_terms: set[str],
    profile_terms: set[str],
    profile_text: str,
    require_qa: bool,
) -> float:
    if require_qa:
        qa_score = 0.55 if profile_terms & QA_TERMS else 0.0
    else:
        qa_score = 0.0

    if not required_terms:
        term_score = 0.45
    else:
        term_score = len(required_terms & profile_terms) / max(len(required_terms), 1)

    role_bonus = 0.15 if any(term in profile_text.lower() for term in required_terms) else 0.0
    return min(1.0, (0.70 * term_score) + qa_score + role_bonus)


def _reason(employee: dict[str, Any], score: float, require_qa: bool) -> str:
    metadata = employee.get("metadata") if isinstance(employee.get("metadata"), dict) else {}
    name = employee.get("name") or metadata.get("name") or employee.get("id")
    role = employee.get("role") or metadata.get("role") or "profile"
    prefix = "QA ownership" if require_qa else "Assignment"
    return f"{prefix} repaired with {name} ({role}) using deterministic profile match {score:.0%}."
