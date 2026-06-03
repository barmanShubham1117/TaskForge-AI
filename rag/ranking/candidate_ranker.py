from __future__ import annotations

from typing import Any, Dict, List

from models.retrieval import RetrievalCandidate
from rag.retrieval.query_builder import extract_profile_terms
from utils.logger import get_logger

logger = get_logger(__name__)


class CandidateRanker:
    """Apply deterministic retrieval ranking without external rerankers."""

    def rank(
        self,
        raw_results: List[Dict[str, Any]],
        task_skill_terms: List[str],
    ) -> List[RetrievalCandidate]:
        candidates = [
            self._build_candidate(result, task_skill_terms)
            for result in raw_results
        ]
        candidates.sort(key=lambda candidate: candidate.combined_score, reverse=True)
        logger.debug("Ranked %s retrieval candidates", len(candidates))
        return candidates

    def _build_candidate(
        self,
        result: Dict[str, Any],
        task_skill_terms: List[str],
    ) -> RetrievalCandidate:
        metadata = result.get("metadata") or {}
        skills = self._parse_skills(metadata.get("skills", []))
        semantic_score = self._bounded_score(1.0 - float(result.get("distance", 0.0) or 0.0))
        skill_overlap_score = self._skill_overlap_score(task_skill_terms, skills, metadata)
        combined_score = (0.6 * semantic_score) + (0.4 * skill_overlap_score)

        return RetrievalCandidate(
            employee_id=str(result.get("id", "")),
            name=str(metadata.get("name", "")),
            role=str(metadata.get("role", "")),
            skills=skills,
            availability=str(metadata.get("availability", "")),
            experience=int(metadata.get("experience", 0) or 0),
            semantic_score=semantic_score,
            skill_overlap_score=skill_overlap_score,
            combined_score=combined_score,
            metadata=metadata,
        )

    def _parse_skills(self, skills: Any) -> List[str]:
        if isinstance(skills, str):
            return [skill.strip() for skill in skills.split(",") if skill.strip()]

        if isinstance(skills, list):
            return [str(skill).strip() for skill in skills if str(skill).strip()]

        return []

    def _skill_overlap_score(
        self,
        task_skill_terms: List[str],
        skills: List[str],
        metadata: Dict[str, Any] | None = None,
    ) -> float:
        profile_text = " ".join(
            [
                " ".join(skills),
                str((metadata or {}).get("role", "")),
                str((metadata or {}).get("additional_info", "")),
            ]
        )
        profile_terms = set(extract_profile_terms(profile_text))
        matched_skills = sum(
            1
            for term in task_skill_terms
            if term.lower() in profile_terms
        )
        return matched_skills / max(len(task_skill_terms), 1)

    def _bounded_score(self, score: float) -> float:
        return max(0.0, min(score, 1.0))
