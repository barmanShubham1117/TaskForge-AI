from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

from agents.assigner.profile_scorer import CandidateProfileScore
from models.retrieval import RetrievalCandidate
from utils.logger import get_logger

logger = get_logger(__name__)


@dataclass(frozen=True)
class AssignmentPolicyResult:
    needs_llm: bool
    method: str
    top_candidate: Optional[RetrievalCandidate]
    top_candidates: List[RetrievalCandidate]
    score_margin: Optional[float]
    top_profile_score: Optional[CandidateProfileScore]
    profile_scores: Dict[str, CandidateProfileScore]
    reason: str


class AssignmentPolicy:
    def decide(
        self,
        candidates: List[RetrievalCandidate],
        profile_scores: List[CandidateProfileScore],
    ) -> AssignmentPolicyResult:
        profile_scores_by_id = {
            score.employee_id: score
            for score in profile_scores
        }

        if not candidates:
            return AssignmentPolicyResult(
                needs_llm=False,
                method="fallback_unassigned",
                top_candidate=None,
                top_candidates=[],
                score_margin=None,
                top_profile_score=None,
                profile_scores=profile_scores_by_id,
                reason="no_candidates",
            )

        candidates_by_id = {candidate.employee_id: candidate for candidate in candidates}
        eligible_scores = [score for score in profile_scores if not score.disqualified]
        if not eligible_scores:
            eligible_scores = profile_scores

        sorted_scores = sorted(eligible_scores, key=lambda score: score.final_score, reverse=True)
        top_score = sorted_scores[0]
        second_score = sorted_scores[1].final_score if len(sorted_scores) > 1 else 0.0
        score_margin = round(top_score.final_score - second_score, 6) if len(sorted_scores) > 1 else None
        top_candidate = candidates_by_id.get(top_score.employee_id)

        if top_candidate is None:
            return AssignmentPolicyResult(
                needs_llm=False,
                method="fallback_unassigned",
                top_candidate=None,
                top_candidates=[],
                score_margin=score_margin,
                top_profile_score=top_score,
                profile_scores=profile_scores_by_id,
                reason="top_candidate_missing",
            )

        deterministic_reason = _deterministic_reason(top_score, score_margin, len(sorted_scores))
        if deterministic_reason:
            logger.info(
                "Assignment policy selected %s deterministically; method=%s",
                top_candidate.employee_id,
                deterministic_reason,
            )
            return AssignmentPolicyResult(
                needs_llm=False,
                method="deterministic",
                top_candidate=top_candidate,
                top_candidates=[],
                score_margin=score_margin,
                top_profile_score=top_score,
                profile_scores=profile_scores_by_id,
                reason=deterministic_reason,
            )

        top_candidates = [
            candidates_by_id[score.employee_id]
            for score in sorted_scores[:3]
            if score.employee_id in candidates_by_id
        ]
        if len(sorted_scores) >= 2 and top_score.final_score >= 0.45:
            logger.warning(
                "Assignment policy requires LLM tie-break; reason=ambiguous_candidates candidates=%s",
                [candidate.employee_id for candidate in top_candidates],
            )
            return AssignmentPolicyResult(
                needs_llm=True,
                method="llm_tiebreak",
                top_candidate=None,
                top_candidates=top_candidates,
                score_margin=score_margin,
                top_profile_score=top_score,
                profile_scores=profile_scores_by_id,
                reason="ambiguous_candidates",
            )

        logger.warning(
            "Assignment policy fallback; reason=low_confidence employee_id=%s",
            top_candidate.employee_id,
        )
        return AssignmentPolicyResult(
            needs_llm=False,
            method="fallback_low_confidence",
            top_candidate=top_candidate,
            top_candidates=[],
            score_margin=score_margin,
            top_profile_score=top_score,
            profile_scores=profile_scores_by_id,
            reason="low_confidence",
        )


def _deterministic_reason(
    top_score: CandidateProfileScore,
    score_margin: Optional[float],
    eligible_count: int,
) -> str:
    if (
        top_score.final_score >= 0.70
        and top_score.role_fit_score >= 0.75
        and top_score.skill_fit_score >= 0.40
    ):
        return "strong_profile_fit"

    if (
        top_score.final_score >= 0.62
        and top_score.role_fit_score == 1.0
        and top_score.skill_fit_score >= 0.50
    ):
        return "preferred_role_skill_fit"

    if (
        score_margin is not None
        and score_margin >= 0.08
        and top_score.final_score >= 0.58
        and top_score.role_fit_score >= 0.75
    ):
        return "clear_score_margin"

    if eligible_count == 1 and top_score.final_score >= 0.50:
        return "single_eligible_candidate"

    return ""


__all__ = ["AssignmentPolicy", "AssignmentPolicyResult"]
