from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

from agents.assigner.task_classifier import TaskClassification
from models.retrieval import RetrievalCandidate
from rag.retrieval.query_builder import extract_profile_terms
from utils.logger import get_logger

logger = get_logger(__name__)


@dataclass(frozen=True)
class CandidateProfileScore:
    employee_id: str
    base_retrieval_score: float
    role_fit_score: float
    skill_fit_score: float
    availability_score: float
    experience_score: float
    workload_score: float
    final_score: float
    disqualified: bool
    disqualification_reason: str
    matched_terms: List[str]


BROAD_COMPATIBLE_WORDS: Dict[str, List[str]] = {
    "frontend": ["frontend", "full stack", "ux"],
    "backend": ["backend", "full stack", "ai"],
    "qa": ["qa", "test", "automation", "full stack"],
    "devops": ["devops", "cloud", "security"],
    "cloud": ["cloud", "devops", "security"],
    "security": ["security", "backend", "devops"],
    "ai": ["ai", "data", "backend"],
    "data": ["data", "ai", "backend"],
    "design": ["ux", "design", "frontend"],
    "product": ["product", "project", "business"],
    "full_stack": ["full stack", "frontend", "backend"],
}


class CandidateProfileScorer:
    def score_candidates(
        self,
        candidates: List[RetrievalCandidate],
        classification: TaskClassification,
    ) -> List[CandidateProfileScore]:
        scores = [
            self.score_candidate(candidate, classification)
            for candidate in candidates
        ]
        if scores and all(score.disqualified for score in scores):
            logger.warning("All candidates are weak fits; retaining all candidates for fallback policy")
            scores = [
                CandidateProfileScore(
                    employee_id=score.employee_id,
                    base_retrieval_score=score.base_retrieval_score,
                    role_fit_score=score.role_fit_score,
                    skill_fit_score=score.skill_fit_score,
                    availability_score=score.availability_score,
                    experience_score=score.experience_score,
                    workload_score=score.workload_score,
                    final_score=score.final_score,
                    disqualified=False,
                    disqualification_reason="all_candidates_weak_fit",
                    matched_terms=score.matched_terms,
                )
                for score in scores
            ]
        return scores

    def score_candidate(
        self,
        candidate: RetrievalCandidate,
        classification: TaskClassification,
    ) -> CandidateProfileScore:
        base_retrieval_score = _clamp(candidate.combined_score)
        role_fit_score = _role_fit_score(candidate.role, classification)
        skill_fit_score, matched_terms = _skill_fit_score(candidate, classification.required_profile_terms)
        availability_score = _availability_score(candidate.availability)
        experience_score = _experience_score(candidate.experience)
        workload_score = 0.5
        final_score = _round_score(
            (0.30 * base_retrieval_score)
            + (0.30 * role_fit_score)
            + (0.20 * skill_fit_score)
            + (0.10 * availability_score)
            + (0.05 * experience_score)
            + (0.05 * workload_score)
        )

        disqualified = (
            classification.primary_category != "unknown"
            and role_fit_score == 0.0
            and skill_fit_score < 0.25
        )
        reason = "role_and_skill_mismatch" if disqualified else ""

        logger.info(
            "Candidate %s scored final=%.3f role=%.3f skill=%.3f",
            candidate.employee_id,
            final_score,
            role_fit_score,
            skill_fit_score,
        )

        return CandidateProfileScore(
            employee_id=candidate.employee_id,
            base_retrieval_score=base_retrieval_score,
            role_fit_score=role_fit_score,
            skill_fit_score=skill_fit_score,
            availability_score=availability_score,
            experience_score=experience_score,
            workload_score=workload_score,
            final_score=final_score,
            disqualified=disqualified,
            disqualification_reason=reason,
            matched_terms=matched_terms,
        )


def _role_fit_score(role: str, classification: TaskClassification) -> float:
    normalized_role = role.strip().lower()
    preferred_roles = {item.lower() for item in classification.preferred_roles}
    acceptable_roles = {item.lower() for item in classification.acceptable_roles}

    if normalized_role in preferred_roles:
        return 1.0
    if normalized_role in acceptable_roles:
        return 0.75
    if classification.primary_category == "unknown":
        return 0.5

    broad_words = BROAD_COMPATIBLE_WORDS.get(classification.primary_category, [])
    if any(word in normalized_role for word in broad_words):
        return 0.25
    return 0.0


def _skill_fit_score(
    candidate: RetrievalCandidate,
    required_terms: List[str],
) -> Tuple[float, List[str]]:
    required = [term for term in required_terms if term.strip()]
    if not required:
        return 0.5, []

    profile_text = " ".join(
        [
            " ".join(candidate.skills),
            candidate.role,
            str(candidate.metadata.get("additional_info", "")),
        ]
    )
    profile_terms = set(extract_profile_terms(profile_text))
    matched_terms = [term for term in required if term in profile_terms]
    return _clamp(len(matched_terms) / max(len(required), 1)), matched_terms


def _availability_score(availability: str) -> float:
    normalized = availability.strip().lower()
    if normalized == "high":
        return 1.0
    if normalized == "medium":
        return 0.7
    if normalized == "low":
        return 0.35
    return 0.5


def _experience_score(experience: int) -> float:
    if experience <= 0:
        return 0.0
    if experience <= 2:
        return 0.35
    if experience <= 4:
        return 0.60
    if experience <= 7:
        return 0.80
    return 1.0


def _clamp(value: float) -> float:
    return max(0.0, min(1.0, float(value)))


def _round_score(value: float) -> float:
    return round(_clamp(value), 6)


__all__ = ["CandidateProfileScore", "CandidateProfileScorer"]
