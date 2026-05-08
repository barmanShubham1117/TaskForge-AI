import json
import time
from typing import Any, Dict

from logger import get_logger
from services.llm_service import LLMService
from models.sprint_model import SPRINT_PLAN_JSON_SCHEMA, SprintPlan, validate_sprint_plan


class PlannerAgent:
    """Expert sprint series planner agent."""

    def __init__(self) -> None:
        self.logger = get_logger(__name__)

    def _validate_transcript(self, transcript: str) -> None:
        if not transcript or not transcript.strip():
            raise ValueError('Meeting transcript must not be empty.')
        if len(transcript.strip()) < 50:
            self.logger.warning('Transcript is very short; output may lack detail.')

    def _build_prompt(self, transcript: str) -> str:
        schema_text = json.dumps(SPRINT_PLAN_JSON_SCHEMA, indent=2)
        return (
            "Create a structured sprint series plan from the meeting transcript below. "
            "Your response must be valid JSON only and must conform exactly to the provided schema. "
            "Do not add any extra fields. Use one or more sprints as needed based on the transcript.\n\n"
            "Schema:\n"
            f"{schema_text}\n\n"
            "Meeting transcript:\n"
            '"""\n'
            f"{transcript.strip()}\n"
            '"""'
        )

    def plan_from_transcript(self, transcript: str) -> Dict[str, Any]:
        self.logger.info('Starting sprint planning from transcript.')
        self._validate_transcript(transcript)

        start_time = time.perf_counter()
        prompt = self._build_prompt(transcript)
        service = LLMService()
        llm_response = service.generate_sprint_plan(prompt, SPRINT_PLAN_JSON_SCHEMA)
        self.logger.debug('Response from LLM: %s', llm_response)
        self.logger.debug('Validating LLM response data.')
        validated_plan = validate_sprint_plan(llm_response)
        output = {
            'plan': validated_plan.to_dict(),
            # 'llm_source': llm_response['source'],
            # 'llm_elapsed_seconds': llm_response['elapsed_seconds'],
            'total_elapsed_seconds': round(time.perf_counter() - start_time, 3),
        }
        self.logger.info('Sprint planning completed successfully in %.2fs', output['total_elapsed_seconds'])
        return output


def create_planner_agent() -> PlannerAgent:
    return PlannerAgent()

# if __name__ == "__main__":
#     agent = create_planner_agent()
#     plan =  agent.plan_from_transcript("Build a login page.")
#     print(json.dumps(plan, indent=2))