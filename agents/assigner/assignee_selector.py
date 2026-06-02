from __future__ import annotations

from dataclasses import dataclass
import json
from typing import TYPE_CHECKING, List, Optional

from models.retrieval import RetrievalCandidate
from models.assignment import TIEBREAK_SELECTION_JSON_SCHEMA
from utils.logger import get_logger
from agents.assigner.candidate_evaluator import EvaluationResult
from agents.assigner.prompts.tiebreak_assignment_v1 import TIEBREAK_ASSIGNMENT_PROMPT_V1
from agents.assigner.validators import AssignmentValidator

if TYPE_CHECKING:
    from services.llm_service import LLMService

logger = get_logger(__name__)


@dataclass
class SelectionResult:
    assignee: str
    method: str
    llm_used: bool
    score_margin: Optional[float]


class AssigneeSelector:
    def __init__(self, llm_service: "LLMService") -> None:
        self.llm_service = llm_service

    def select(
        self,
        task_id: str,
        task_context: str,
        evaluation_result: EvaluationResult,
    ) -> SelectionResult:
        if evaluation_result.method == "fallback_unassigned":
            logger.warning("Task %s has no candidates; marking as UNASSIGNED", task_id)
            return SelectionResult(
                assignee="UNASSIGNED",
                method="fallback",
                llm_used=False,
                score_margin=None,
            )

        if not evaluation_result.needs_llm:
            top_candidate = evaluation_result.top_candidate
            if top_candidate is None:
                logger.error("Deterministic selection requested but no top candidate provided for task %s", task_id)
                return SelectionResult(
                    assignee="UNASSIGNED",
                    method="fallback",
                    llm_used=False,
                    score_margin=evaluation_result.score_margin,
                )

            logger.info("Task %s assigned deterministically to %s", task_id, top_candidate.employee_id)
            return SelectionResult(
                assignee=top_candidate.employee_id,
                method="deterministic",
                llm_used=False,
                score_margin=evaluation_result.score_margin,
            )

        return self._select_with_llm(task_id, task_context, evaluation_result)

    def _select_with_llm(
        self,
        task_id: str,
        task_context: str,
        evaluation_result,
    ) -> SelectionResult:
        top_candidates = evaluation_result.top_candidates or []
        candidate_ids = [candidate.employee_id for candidate in top_candidates]
        logger.warning("Task %s requires LLM tie-breaking among %d candidates", task_id, len(candidate_ids))

        if not candidate_ids:
            logger.error("No top candidates available for LLM tie-breaking on task %s", task_id)
            return SelectionResult(
                assignee="UNASSIGNED",
                method="fallback",
                llm_used=False,
                score_margin=evaluation_result.score_margin,
            )

        prompt = self._build_prompt(task_id, task_context, top_candidates)
        try:
            response = self.llm_service.generate_sprint_plan(prompt, TIEBREAK_SELECTION_JSON_SCHEMA)
            selected_employee_id = AssignmentValidator.validate_selected_employee(response, candidate_ids)
            logger.info("Task %s LLM tie-break selected %s", task_id, selected_employee_id)
            return SelectionResult(
                assignee=selected_employee_id,
                method="llm_tiebreak",
                llm_used=True,
                score_margin=evaluation_result.score_margin,
            )
        except Exception as error:  # noqa: BLE001
            logger.error("Task %s LLM selection failed: %s", task_id, error)
            fallback_candidate = top_candidates[0]
            logger.warning("Falling back to top candidate %s for task %s", fallback_candidate.employee_id, task_id)
            return SelectionResult(
                assignee=fallback_candidate.employee_id,
                method="fallback",
                llm_used=True,
                score_margin=evaluation_result.score_margin,
            )

    def _build_prompt(self, task_id: str, task_context: str, candidates: List[RetrievalCandidate]) -> str:
        candidate_entries = [
            {
                "employee_id": candidate.employee_id,
                "name": candidate.name,
                "role": candidate.role,
                "skills": candidate.skills,
                "availability": candidate.availability,
                "experience": candidate.experience,
                "combined_score": candidate.combined_score,
            }
            for candidate in candidates
        ]
        task_payload = {
            "task_id": task_id,
            "task_description": task_context,
            "candidates": candidate_entries,
        }
        constraints = "\n- ".join(TIEBREAK_ASSIGNMENT_PROMPT_V1.constraints)

        return "\n".join(
            [
                TIEBREAK_ASSIGNMENT_PROMPT_V1.role,
                TIEBREAK_ASSIGNMENT_PROMPT_V1.task,
                "Input schema:",
                TIEBREAK_ASSIGNMENT_PROMPT_V1.input_schema,
                "Output schema:",
                TIEBREAK_ASSIGNMENT_PROMPT_V1.output_schema,
                "Constraints:",
                f"- {constraints}",
                "",
                "Task data:",
                json.dumps(task_payload, indent=2),
            ]
        )


__all__ = ["AssigneeSelector", "SelectionResult"]
