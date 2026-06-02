from typing import TYPE_CHECKING, List, Optional

from utils.logger import get_logger
from agents.assigner.assignee_selector import AssigneeSelector
from agents.assigner.candidate_evaluator import CandidateEvaluator
from agents.assigner.reasoning_generator import ReasoningGenerator
from models.assignment import AssignmentBatchResult, AssignmentDecision, SelectionMetadata
from models.retrieval import RetrievalCandidate, TaskRetrievalResult

if TYPE_CHECKING:
    from services.llm_service import LLMService

logger = get_logger(__name__)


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


def create_assigner_agent() -> AssignerAgent:
    return AssignerAgent()
