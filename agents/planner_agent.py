from __future__ import annotations

import json
from dataclasses import asdict, is_dataclass
from typing import Any

from models.sprint_model import PLANNER_OUTPUT_JSON_SCHEMA, LegacySprintPlan, PlannerOutput
from services.planner_service import PlannerService
from utils.logger import get_logger


PLANNER_SYSTEM_PROMPT = """You are a sprint planning expert.
Generate a complete sprint plan structure from transcript context and clarification artifacts.
Never assign employees.
Never perform employee retrieval.
Never evaluate plan quality.
Never include analysis, explanation, markdown, or prose around the JSON output.
Return JSON only."""

PLANNER_USER_PROMPT_TEMPLATE = """Input:
- transcript: {transcript}
- clarification_artifacts: {clarification_artifacts}

Output schema:
{output_schema}

Rules:
- Use exactly these root fields: epics, tasks, sprints.
- Use exactly the field names defined in the schema.
- Use priority values: low, medium, high, critical.
- Use positive integer story_points.
- Use dependencies as an array of task IDs only.
- Use epic_id and sprint_id references from the same output.
- Do not invent employees, names, assignees, owners, or assignment details.
- Do not include any fields other than the schema.
- Return only a JSON object."""


class PlannerAgent:
    """Build a Phase 2 sprint plan from transcript and clarification artifacts."""

    def __init__(self, planner_service: PlannerService | None = None) -> None:
        self.logger = get_logger(__name__)
        self.planner_service = planner_service or PlannerService()

    def generate_plan(
        self,
        transcript: str,
        clarification_artifacts: Any,
    ) -> PlannerOutput:
        self._validate_transcript(transcript)
        prompt = self.build_prompt(transcript, clarification_artifacts)
        self.logger.info("Generating planner output from transcript and clarification artifacts.")
        return self.planner_service.generate(prompt)

    def build_prompt(self, transcript: str, clarification_artifacts: Any) -> str:
        artifact_payload = self._serialize_clarification_artifacts(clarification_artifacts)
        return "\n\n".join(
            [
                PLANNER_SYSTEM_PROMPT,
                PLANNER_USER_PROMPT_TEMPLATE.format(
                    transcript=transcript.strip(),
                    clarification_artifacts=json.dumps(artifact_payload, sort_keys=True),
                    output_schema=json.dumps(PLANNER_OUTPUT_JSON_SCHEMA, sort_keys=True),
                ),
            ]
        )

    def plan_from_transcript(self, transcript: str) -> dict[str, Any]:
        """Compatibility wrapper for older callers during Phase 2 migration."""
        output = self.generate_plan(transcript, clarification_artifacts={})
        return {"plan": LegacySprintPlan.from_planner_output(output).to_dict()}

    def _validate_transcript(self, transcript: str) -> None:
        if not isinstance(transcript, str) or not transcript.strip():
            raise ValueError("Transcript must not be empty.")

    def _serialize_clarification_artifacts(self, clarification_artifacts: Any) -> Any:
        if clarification_artifacts is None:
            return {}
        if is_dataclass(clarification_artifacts):
            return asdict(clarification_artifacts)
        if isinstance(clarification_artifacts, dict):
            return clarification_artifacts
        if hasattr(clarification_artifacts, "to_dict"):
            return clarification_artifacts.to_dict()
        return clarification_artifacts


def create_planner_agent() -> PlannerAgent:
    return PlannerAgent()


__all__ = [
    "PLANNER_SYSTEM_PROMPT",
    "PLANNER_USER_PROMPT_TEMPLATE",
    "PlannerAgent",
    "create_planner_agent",
]
