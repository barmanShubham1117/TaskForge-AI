from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from models.retrieval import RetrievalCandidate
from utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class EvaluationResult:
    needs_llm: bool
    method: str
    top_candidate: Optional[RetrievalCandidate] = None
    top_candidates: Optional[List[RetrievalCandidate]] = None
    score_margin: Optional[float] = None


class CandidateEvaluator:
    def evaluate(
        self,
        candidates: List[RetrievalCandidate],
        margin_threshold: float = 0.15,
    ) -> EvaluationResult:
        logger.debug("Evaluating %d candidates with margin threshold %.2f", len(candidates), margin_threshold)

        if not candidates:
            logger.warning("No candidates available for deterministic assignment")
            return EvaluationResult(needs_llm=False, method="fallback_unassigned")

        sorted_candidates = sorted(candidates, key=lambda candidate: candidate.combined_score, reverse=True)
        top_candidate = sorted_candidates[0]
        score_margin = None

        if len(sorted_candidates) == 1:
            logger.debug("A single candidate is available; selecting deterministically")
            return EvaluationResult(
                needs_llm=False,
                method="deterministic",
                top_candidate=top_candidate,
                score_margin=None,
            )

        score_margin = round(top_candidate.combined_score - sorted_candidates[1].combined_score, 6)
        logger.debug("Top score margin computed as %.4f", score_margin)

        if score_margin >= margin_threshold:
            logger.info(
                "Deterministic selection is possible with a clear winner (margin %.4f)",
                score_margin,
            )
            return EvaluationResult(
                needs_llm=False,
                method="deterministic",
                top_candidate=top_candidate,
                score_margin=score_margin,
            )

        logger.warning(
            "Candidate scores are close (margin %.4f); LLM tie-breaking is required",
            score_margin,
        )
        return EvaluationResult(
            needs_llm=True,
            method="llm_tiebreak",
            top_candidates=sorted_candidates[:3],
            score_margin=score_margin,
        )
