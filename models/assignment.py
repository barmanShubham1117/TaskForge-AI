from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


ASSIGNMENT_DECISION_JSON_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "properties": {
        "task_id": {"type": "string"},
        "assignee": {"type": "string"},
        "reasoning_summary": {"type": "string"},
    },
    "required": ["task_id", "assignee", "reasoning_summary"],
    "additionalProperties": False,
}

TIEBREAK_SELECTION_JSON_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "properties": {
        "selected_employee_id": {"type": "string"},
    },
    "required": ["selected_employee_id"],
    "additionalProperties": False,
}

REASONING_SUMMARY_JSON_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "properties": {
        "reasoning_summary": {"type": "string"},
    },
    "required": ["reasoning_summary"],
    "additionalProperties": False,
}


@dataclass
class SelectionMetadata:
    selection_method: str  # "deterministic" | "llm_tiebreak" | "fallback"
    candidates_evaluated: int
    top_candidate_score: float
    score_margin: Optional[float]
    llm_used: bool


@dataclass
class AssignmentDecision:
    task_id: str
    assignee: str
    reasoning_summary: str
    selection_metadata: SelectionMetadata


@dataclass
class AssignmentBatchResult:
    assignments: List[AssignmentDecision] = field(default_factory=list)
    total_tasks: int = 0
    successful_assignments: int = 0
    failed_task_ids: List[str] = field(default_factory=list)


__all__ = [
    "ASSIGNMENT_DECISION_JSON_SCHEMA",
    "TIEBREAK_SELECTION_JSON_SCHEMA",
    "REASONING_SUMMARY_JSON_SCHEMA",
    "SelectionMetadata",
    "AssignmentDecision",
    "AssignmentBatchResult",
]
