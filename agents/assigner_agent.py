from typing import TYPE_CHECKING, List, Optional

from utils.logger import get_logger
from agents.assigner.assignment_policy import AssignmentPolicy
from agents.assigner.assignee_selector import AssigneeSelector
from agents.assigner.candidate_evaluator import CandidateEvaluator
from agents.assigner.profile_scorer import CandidateProfileScorer
from agents.assigner.reasoning_generator import ReasoningGenerator
from agents.assigner.task_classifier import TaskClassifier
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
        self.task_classifier = TaskClassifier()
        self.profile_scorer = CandidateProfileScorer()
        self.assignment_policy = AssignmentPolicy()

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
        classification = self.task_classifier.classify(retrieval_result.query_used)
        self.logger.info(
            "Task %s classified as %s; terms=%s",
            retrieval_result.task_id,
            classification.primary_category,
            classification.matched_terms,
        )
        profile_scores = self.profile_scorer.score_candidates(candidates, classification)
        for score in profile_scores:
            self.logger.info(
                "Task %s candidate %s scored final=%.3f role=%.3f skill=%.3f",
                retrieval_result.task_id,
                score.employee_id,
                score.final_score,
                score.role_fit_score,
                score.skill_fit_score,
            )

        policy_result = self.assignment_policy.decide(candidates, profile_scores)
        selection_result = self.assignee_selector.select_from_policy(
            task_id=retrieval_result.task_id,
            task_context=retrieval_result.query_used,
            policy_result=policy_result,
            task_category=classification.primary_category,
            required_profile_terms=classification.required_profile_terms,
        )
        selected_candidate = self._find_selected_candidate(candidates, selection_result.assignee)
        selected_profile_score = policy_result.profile_scores.get(selection_result.assignee)
        reasoning_summary = self.reasoning_generator.generate(
            task_id=retrieval_result.task_id,
            task_context=retrieval_result.query_used,
            selection_result=selection_result,
            selected_candidate=selected_candidate,
            all_candidates=policy_result.top_candidates or candidates,
            profile_score=selected_profile_score,
        )

        top_candidate_score = (
            policy_result.top_profile_score.final_score
            if policy_result.top_profile_score is not None
            else self._top_candidate_score(candidates)
        )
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
