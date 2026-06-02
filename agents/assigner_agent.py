import json
import time
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from utils.logger import get_logger
from agents.assigner.assignee_selector import AssigneeSelector
from agents.assigner.candidate_evaluator import CandidateEvaluator
from agents.assigner.reasoning_generator import ReasoningGenerator
from models.assignment import AssignmentBatchResult, AssignmentDecision, SelectionMetadata
from models.retrieval import RetrievalCandidate, TaskRetrievalResult
from models.sprint_model import LegacySprintPlan, Task, validate_sprint_plan

if TYPE_CHECKING:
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
    """Assign tasks to retrieved employee candidates."""

    def __init__(
        self,
        llm_service: Optional["LLMService"] = None,
        margin_threshold: float = 0.15,
    ) -> None:
        self.logger = get_logger(__name__)
        if llm_service is None:
            from services.llm_service import LLMService

            llm_service = LLMService()

        self.llm_service = llm_service
        self.margin_threshold = margin_threshold
        self.candidate_evaluator = CandidateEvaluator()
        self.assignee_selector = AssigneeSelector(self.llm_service)
        self.reasoning_generator = ReasoningGenerator(self.llm_service)

        # Legacy Phase 1 dependency retained for assign_sprint_plan compatibility.
        self.retrieval_tools: Optional["RetrievalTools"] = None

    def assign_batch(
        self,
        retrieval_results: List[TaskRetrievalResult],
    ) -> AssignmentBatchResult:
        """Assign a batch of tasks from Phase 2 retrieval results."""
        assignments: List[AssignmentDecision] = []
        failed_task_ids: List[str] = []

        for retrieval_result in retrieval_results:
            try:
                decision = self.assign_single(retrieval_result)
                assignments.append(decision)
                self.logger.info(
                    "Task %s assigned to %s via %s",
                    decision.task_id,
                    decision.assignee,
                    decision.selection_metadata.selection_method,
                )
            except Exception as error:  # noqa: BLE001
                self.logger.error("Failed to assign task %s: %s", retrieval_result.task_id, error)
                failed_task_ids.append(retrieval_result.task_id)

        return AssignmentBatchResult(
            assignments=assignments,
            total_tasks=len(retrieval_results),
            successful_assignments=len(assignments),
            failed_task_ids=failed_task_ids,
        )

    def assign_single(self, retrieval_result: TaskRetrievalResult) -> AssignmentDecision:
        """Assign one task from its retrieved employee candidates."""
        candidates = retrieval_result.candidates
        evaluation_result = self.candidate_evaluator.evaluate(
            candidates,
            margin_threshold=self.margin_threshold,
        )
        selection_result = self.assignee_selector.select(
            task_id=retrieval_result.task_id,
            task_context=retrieval_result.query_used,
            evaluation_result=evaluation_result,
        )
        selected_candidate = self._find_selected_candidate(candidates, selection_result.assignee)
        reasoning_summary = self.reasoning_generator.generate(
            task_id=retrieval_result.task_id,
            task_context=retrieval_result.query_used,
            selection_result=selection_result,
            selected_candidate=selected_candidate,
            all_candidates=evaluation_result.top_candidates or candidates,
        )

        top_candidate_score = self._top_candidate_score(candidates)
        return AssignmentDecision(
            task_id=retrieval_result.task_id,
            assignee=selection_result.assignee,
            reasoning_summary=reasoning_summary,
            selection_metadata=SelectionMetadata(
                selection_method=selection_result.method,
                candidates_evaluated=len(candidates),
                top_candidate_score=top_candidate_score,
                score_margin=selection_result.score_margin,
                llm_used=selection_result.llm_used,
            ),
        )

    def _find_selected_candidate(
        self,
        candidates: List[RetrievalCandidate],
        assignee: str,
    ) -> Optional[RetrievalCandidate]:
        for candidate in candidates:
            if candidate.employee_id == assignee:
                return candidate
        return None

    def _top_candidate_score(self, candidates: List[RetrievalCandidate]) -> float:
        if not candidates:
            return 0.0
        return max(candidate.combined_score for candidate in candidates)

    def _ensure_legacy_retrieval_tools(self) -> None:
        if self.retrieval_tools is None:
            from tools.retrieval_tools import RetrievalTools

            self.retrieval_tools = RetrievalTools()

    def assign_sprint_plan(self, sprint_plan: Dict[str, Any]) -> Dict[str, Any]:
        """Assign sprint plan tasks to the best-matching employees."""
        start_time = time.perf_counter()
        validated_plan = validate_sprint_plan(sprint_plan)
        self._ensure_legacy_retrieval_tools()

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
        sprint_plan: LegacySprintPlan,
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
