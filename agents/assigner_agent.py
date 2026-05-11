import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

# Add project root to sys.path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from logger import get_logger
from models.sprint_model import SprintPlan, Task, validate_sprint_plan
from services.llm_service import LLMService
from tools.retrieval_tools import RetrievalTools

logger = get_logger(__name__)

ASSIGNMENT_OUTPUT_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "properties": {
        "assignments": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "task_id": {"type": "string"},
                    "assignee_name": {"type": "string"}
                },
                "required": ["task_id", "assignee_name"],
                "additionalProperties": False
            }
        }
    },
    "required": ["assignments"],
    "additionalProperties": False
}


class AssignerAgent:
    """Assign tasks in a sprint plan to retrieved employee candidates."""

    def __init__(self) -> None:
        self.logger = get_logger(__name__)
        self.retrieval_tools = RetrievalTools()
        self.llm_service = LLMService()

    def assign_sprint_plan(self, sprint_plan: Dict[str, Any]) -> Dict[str, Any]:
        """Assign sprint plan tasks to the best-matching employees."""
        start_time = time.perf_counter()
        validated_plan = validate_sprint_plan(sprint_plan)

        tasks = [task for sprint in validated_plan.sprints for task in sprint.tasks]
        if not tasks:
            self.logger.warning("Sprint plan contains no tasks to assign")
            return {
                "plan": validated_plan.to_dict(),
                "total_elapsed_seconds": round(time.perf_counter() - start_time, 3)
            }

        self.logger.info(f"Assigning {len(tasks)} tasks in a single batched LLM call")
        candidates_map = self._retrieve_candidates_for_tasks(tasks)

        prompt = self._build_batch_prompt(tasks, candidates_map)
        assignments = self._call_llm_for_assignments(prompt)

        plan_with_assignments = self._validate_and_merge_assignments(validated_plan, assignments, candidates_map)
        elapsed = round(time.perf_counter() - start_time, 3)
        self.logger.info("Sprint plan assignment completed in %.2fs", elapsed)

        return {
            "plan": plan_with_assignments,
            "total_elapsed_seconds": elapsed
        }

    def _retrieve_candidates_for_tasks(self, tasks: List[Task]) -> Dict[str, List[Dict[str, Any]]]:
        """Retrieve candidate lists for each task, falling back to available candidates when necessary."""
        candidates_map: Dict[str, List[Dict[str, Any]]] = {}

        for task in tasks:
            candidates = self.retrieval_tools.find_candidates_for_task(
                task_title=task.title,
                task_description=task.description,
                tags=task.tags,
                n_results=5
            )

            if not candidates:
                self.logger.warning("No candidates found for task %s; falling back to available high-availability candidates", task.id)
                candidates = self.retrieval_tools.find_available_candidates()

            self.logger.info("Task %s has %d candidate(s)", task.id, len(candidates))
            candidates_map[task.id] = candidates

        return candidates_map

    def _build_batch_prompt(self, tasks: List[Task], candidates_map: Dict[str, List[Dict[str, Any]]]) -> str:
        """Build a single prompt for batched task assignment."""
        prompt_lines = [
            "You are a sprint task assignment expert.",
            "Assign each task below to the best-matching candidate.",
            "Rules:",
            "- You MUST only assign from the provided candidate list for each task.",
            "- Do NOT invent or hallucinate names.",
            "- Return ONLY valid JSON matching the schema below.",
            "",
            "Output schema:",
            json.dumps(ASSIGNMENT_OUTPUT_SCHEMA),
            "",
            "Tasks and Candidates:",
            ""
        ]

        for task in tasks:
            task_candidates = candidates_map.get(task.id, [])
            prompt_lines.extend([
                f"--- Task ID: {task.id} ---",
                f"Title: {task.title}",
                f"Description: {task.description}",
                f"Story Points: {task.story_points} | Priority: {task.priority} | Tags: {', '.join(task.tags)}",
                "",
                "Candidates:"
            ])

            if task_candidates:
                prompt_lines.append(self.retrieval_tools.format_candidates_for_prompt(task_candidates))
            else:
                prompt_lines.append("No available candidates for this task.")

            prompt_lines.extend(["", ""])

        prompt_lines.extend([
            "Return a JSON object with an 'assignments' array. Each item must have:",
            "- task_id: The task identifier",
            "- assignee_name: The name of the assigned employee (from the candidate list, or empty string if no suitable match)"
        ])

        return "\n".join(prompt_lines)

    def _call_llm_for_assignments(self, prompt: str) -> Dict[str, str]:
        """Call the LLM to get a batched assignment mapping."""
        try:
            result = self.llm_service.generate_sprint_plan(prompt, ASSIGNMENT_OUTPUT_SCHEMA)
            assignments = {}
            
            if isinstance(result, dict) and "assignments" in result:
                assignment_list = result.get("assignments", [])
                if isinstance(assignment_list, list):
                    for item in assignment_list:
                        if isinstance(item, dict) and "task_id" in item and "assignee_name" in item:
                            task_id = str(item["task_id"]).strip()
                            assignee = str(item["assignee_name"]).strip()
                            assignments[task_id] = assignee

            if not assignments:
                raise ValueError("LLM response did not contain valid assignments array")

            return assignments
        except Exception as error:
            self.logger.error("LLM assignment call failed: %s", error)
            return {}

    def _validate_and_merge_assignments(
        self,
        sprint_plan: SprintPlan,
        assignments: Dict[str, str],
        candidates_map: Dict[str, List[Dict[str, Any]]]
    ) -> Dict[str, Any]:
        """Validate LLM assignments against candidate pools and merge into the plan."""
        for sprint in sprint_plan.sprints:
            for task in sprint.tasks:
                assigned_name = assignments.get(task.id, "").strip()
                valid_names = {
                    "".join(
                        [str(candidate.get("metadata", {}).get("name", "")).strip()]
                    ) for candidate in candidates_map.get(task.id, [])
                }

                if assigned_name and assigned_name in valid_names:
                    task.assignee = assigned_name
                else:
                    if assigned_name:
                        self.logger.warning(
                            "Assignment for task %s was rejected because '%s' is not in candidate pool",
                            task.id,
                            assigned_name
                        )
                    task.assignee = None

        return sprint_plan.to_dict()


def create_assigner_agent() -> AssignerAgent:
    return AssignerAgent()
