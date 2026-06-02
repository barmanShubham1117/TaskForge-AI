from typing import Dict, List, Optional

from models.assignment import AssignmentBatchResult
from models.evaluation.results import AssignmentConfidenceResult
from models.retrieval import RetrievalCandidate, TaskRetrievalResult
from utils.logger import get_logger

logger = get_logger(__name__)


class AssignmentConfidenceScorer:
    def score(
        self,
        retrieval_results: List[TaskRetrievalResult],
        assignment_results: AssignmentBatchResult,
        employee_story_points: Dict[str, int],
        task_skills: Dict[str, List[str]],
        employee_skills: Dict[str, List[str]],
    ) -> AssignmentConfidenceResult:
        if not assignment_results.assignments:
            logger.warning("AssignmentConfidenceScorer received no assignments, returning neutral score")
            return _neutral_result()

        retrieval_by_task = {result.task_id: result for result in retrieval_results}
        total_points = sum(employee_story_points.values()) or 1
        employee_count = max(len(employee_story_points), 1)
        expected_share = total_points / employee_count

        per_task_scores = {}
        skill_components = []
        retrieval_components = []
        workload_components = []
        historical_components = []

        for assignment in assignment_results.assignments:
            task_id = assignment.task_id
            assignee = assignment.assignee
            candidate = _find_candidate(retrieval_by_task.get(task_id), assignee)

            skill_match = _skill_match(
                task_skills.get(task_id, []),
                employee_skills.get(assignee, []),
            )
            retrieval_score = _clamp(candidate.combined_score) if candidate and assignee != "UNASSIGNED" else 0.0
            assigned_points = employee_story_points.get(assignee, 0)
            workload_balance = 1.0 - abs(assigned_points - expected_share) / max(expected_share, 1)
            workload_balance = max(0.0, workload_balance)
            historical_fit = _historical_fit(candidate)

            weighted_skill = 0.40 * skill_match
            weighted_retrieval = 0.30 * retrieval_score
            weighted_workload = 0.20 * workload_balance
            weighted_historical = 0.10 * historical_fit
            per_task_score = weighted_skill + weighted_retrieval + weighted_workload + weighted_historical

            per_task_scores[task_id] = _round_score(_clamp(per_task_score))
            skill_components.append(weighted_skill)
            retrieval_components.append(weighted_retrieval)
            workload_components.append(weighted_workload)
            historical_components.append(weighted_historical)

        score = sum(per_task_scores.values()) / len(per_task_scores)
        logger.debug("Assignment confidence per-task scores: %s", per_task_scores)
        return AssignmentConfidenceResult(
            score=_round_score(_clamp(score)),
            per_task_scores=per_task_scores,
            skill_match_contribution=_round_score(_mean(skill_components)),
            retrieval_score_contribution=_round_score(_mean(retrieval_components)),
            workload_balance_contribution=_round_score(_mean(workload_components)),
            historical_fit_contribution=_round_score(_mean(historical_components)),
        )


def _neutral_result() -> AssignmentConfidenceResult:
    return AssignmentConfidenceResult(
        score=0.5,
        per_task_scores={},
        skill_match_contribution=0.0,
        retrieval_score_contribution=0.0,
        workload_balance_contribution=0.0,
        historical_fit_contribution=0.0,
    )


def _find_candidate(
    retrieval_result: Optional[TaskRetrievalResult],
    assignee: str,
) -> Optional[RetrievalCandidate]:
    if retrieval_result is None:
        return None
    for candidate in retrieval_result.candidates:
        if candidate.employee_id == assignee:
            return candidate
    return None


def _skill_match(required_skills: List[str], assigned_skills: List[str]) -> float:
    if not required_skills:
        return 1.0

    required = {skill.strip().lower() for skill in required_skills if skill.strip()}
    assigned = {skill.strip().lower() for skill in assigned_skills if skill.strip()}
    if not required:
        return 1.0

    matched = len(required & assigned)
    return _clamp(matched / len(required))


def _historical_fit(candidate: Optional[RetrievalCandidate]) -> float:
    if candidate is None:
        return 0.5
    return _clamp(candidate.metadata.get("historical_fit", 0.5))


def _mean(values: List[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def _clamp(value: float) -> float:
    return max(0.0, min(1.0, float(value)))


def _round_score(value: float) -> float:
    return round(value, 6)
