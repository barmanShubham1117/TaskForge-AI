from __future__ import annotations

from typing import List, Optional

from agents.assigner.profile_scorer import CandidateProfileScore
from models.retrieval import RetrievalCandidate
from utils.logger import get_logger

logger = get_logger(__name__)

MAX_REASONING_LENGTH = 150


class DeterministicReasoningGenerator:
    def generate(
        self,
        candidate: Optional[RetrievalCandidate],
        profile_score: Optional[CandidateProfileScore] = None,
    ) -> str:
        if candidate is None:
            return "No suitable candidates found. Manual assignment required."

        matched_terms = (profile_score.matched_terms if profile_score is not None else [])[:3]
        role_phrase = f"their {candidate.role} role"
        skill_phrase = _skill_phrase(matched_terms)
        availability_phrase = " with high availability" if candidate.availability.lower() == "high" else ""
        summary = f"Assigned to {candidate.name} based on {role_phrase}{skill_phrase}{availability_phrase}."

        if len(summary) <= MAX_REASONING_LENGTH:
            logger.info("Deterministic reasoning generated: %s", summary)
            return summary

        fallback = f"Assigned to {candidate.name} based on {candidate.role} fit and relevant profile signals."
        if len(fallback) <= MAX_REASONING_LENGTH:
            logger.info("Deterministic reasoning generated: %s", fallback)
            return fallback

        final_fallback = f"Assigned to {candidate.name} based on the strongest profile match."
        if len(final_fallback) <= MAX_REASONING_LENGTH:
            logger.info("Deterministic reasoning generated: %s", final_fallback)
            return final_fallback

        truncated = final_fallback[: MAX_REASONING_LENGTH - 1].rstrip() + "."
        logger.info("Deterministic reasoning generated: %s", truncated)
        return truncated


def _skill_phrase(matched_terms: List[str]) -> str:
    if not matched_terms:
        return " and the strongest available profile match"
    if len(matched_terms) == 1:
        return f" and matching {matched_terms[0]} skills"
    if len(matched_terms) == 2:
        return f" and matching {matched_terms[0]} and {matched_terms[1]} skills"
    return f" and matching {matched_terms[0]}, {matched_terms[1]}, and {matched_terms[2]} skills"


__all__ = ["DeterministicReasoningGenerator"]
