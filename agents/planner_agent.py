import json
import time
from typing import Any, Dict

from utils.logger import get_logger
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
        return (
            "You are an expert sprint planner. Create a detailed sprint series plan from this meeting transcript.\n\n"
            "Requirements:\n"
            "- Generate sprints series based on the transcript content\n"
            "- Each sprint must have: sprint_name, sprint_number, goal, start_date, end_date, status, release_target, stakeholders, objectives, tasks\n"
            "- Tasks must include: id, title, description, story_points (1-13), priority (High/Medium/Low), status (Planned), assignee (null), dependencies (array), tags (array)\n"
            "- Use realistic dates starting from 2026-05-15\n"
            "- Make the plan comprehensive but focused on the transcript's main topics\n\n"
            f"Transcript:\n{transcript.strip()}\n\n"
            "Return only valid JSON matching the required schema structure."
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