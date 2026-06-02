from __future__ import annotations

import json
from typing import TYPE_CHECKING, List, Optional

from models.retrieval import RetrievalCandidate
from models.assignment import REASONING_SUMMARY_JSON_SCHEMA
from utils.logger import get_logger
from agents.assigner.prompts.reasoning_summary_v1 import REASONING_SUMMARY_PROMPT_V1
from agents.assigner.validators import AssignmentValidator
from agents.assigner.assignee_selector import SelectionResult

if TYPE_CHECKING:
    from services.llm_service import LLMService

logger = get_logger(__name__)


class ReasoningGenerator:
    def __init__(self, llm_service: "LLMService") -> None:
        self.llm_service = llm_service

    def generate(
        self,
        task_id: str,
        task_context: str,
        selection_result: SelectionResult,
        selected_candidate: Optional[RetrievalCandidate],
        all_candidates: List[RetrievalCandidate],
    ) -> str:
        if selection_result.method == "fallback" or selection_result.assignee == "UNASSIGNED":
            logger.warning("Generating fallback reasoning for task %s", task_id)
            return "No suitable candidates found. Manual assignment required."

        if selection_result.method == "deterministic":
            return self._generate_deterministic_reasoning(selected_candidate)

        try:
            return self._generate_llm_reasoning(task_context, selected_candidate, all_candidates)
        except Exception as error:  # noqa: BLE001
            logger.error("LLM reasoning generation failed for task %s: %s", task_id, error)
            return self._generate_fallback_summary(selected_candidate)

    def _generate_deterministic_reasoning(
        self,
        selected_candidate: Optional[RetrievalCandidate],
    ) -> str:
        if not selected_candidate:
            return "No suitable candidates found. Manual assignment required."

        if selected_candidate.skill_overlap_score >= 0.7:
            primary_reason = "highest skill match"
        elif selected_candidate.experience >= 5:
            primary_reason = "strong relevant experience"
        else:
            primary_reason = "best overall fit"

        summary = (
            f"Assigned to {selected_candidate.name} ({selected_candidate.role}) based on {primary_reason}."
        )
        logger.info("Deterministic reasoning generated: %s", summary)
        return summary

    def _generate_llm_reasoning(
        self,
        task_context: str,
        selected_candidate: Optional[RetrievalCandidate],
        all_candidates: List[RetrievalCandidate],
    ) -> str:
        if not selected_candidate:
            raise ValueError("Selected candidate is required for LLM reasoning")

        selected_employee_payload = {
            "name": selected_candidate.name,
            "role": selected_candidate.role,
            "skills": selected_candidate.skills,
            "experience": selected_candidate.experience,
        }
        candidates_payload = [
            {
                "employee_id": candidate.employee_id,
                "name": candidate.name,
                "role": candidate.role,
                "skills": candidate.skills,
                "experience": candidate.experience,
            }
            for candidate in all_candidates
        ]
        constraints = "\n- ".join(REASONING_SUMMARY_PROMPT_V1.constraints)

        prompt = "\n".join(
            [
                REASONING_SUMMARY_PROMPT_V1.role,
                REASONING_SUMMARY_PROMPT_V1.task,
                "Input schema:",
                REASONING_SUMMARY_PROMPT_V1.input_schema,
                "Output schema:",
                REASONING_SUMMARY_PROMPT_V1.output_schema,
                "Constraints:",
                f"- {constraints}",
                "",
                "Task description:",
                task_context,
                "",
                "Selected employee:",
                json.dumps(selected_employee_payload, indent=2),
                "",
                "All evaluated candidates:",
                json.dumps(candidates_payload, indent=2),
            ]
        )

        response = self.llm_service.generate_sprint_plan(prompt, REASONING_SUMMARY_JSON_SCHEMA)
        summary = AssignmentValidator.validate_reasoning_summary(response)
        logger.info("LLM reasoning generated for task: %s", summary)
        return summary

    def _generate_fallback_summary(
        self,
        selected_candidate: Optional[RetrievalCandidate],
    ) -> str:
        if not selected_candidate:
            return "No suitable candidates found. Manual assignment required."
        return f"Assigned to {selected_candidate.name}."


__all__ = ["ReasoningGenerator"]
