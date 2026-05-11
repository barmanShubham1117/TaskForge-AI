import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

# Add project root to sys.path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from logger import get_logger
from rag.retriever import RetrievalPipeline

logger = get_logger(__name__)


class RetrievalTools:
    """Tool layer for agents to query employee candidates via the retrieval pipeline."""

    _instance: Optional["RetrievalTools"] = None

    def __new__(cls) -> "RetrievalTools":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self) -> None:
        if not hasattr(self, "pipeline"):
            self.pipeline = RetrievalPipeline()

    def find_candidates_for_task(self, task_title: str, task_description: str, tags: List[str], n_results: int = 5) -> List[Dict[str, Any]]:
        """Find relevant employee candidates for a task using semantic retrieval."""
        query_parts = [task_title.strip(), task_description.strip()] + [str(tag).strip() for tag in tags if tag]
        query = " ".join([part for part in query_parts if part]).strip()
        if not query:
            logger.warning("Empty task query provided to find_candidates_for_task")
            return []

        logger.info(f"Generated retrieval query for task '{task_title}': '{query}'")
        try:
            candidates = self.pipeline.retrieve_employees(query=query, n_results=n_results)
            logger.info(f"Found {len(candidates)} candidate(s) for task '{task_title}'")
            return candidates
        except Exception as error:
            logger.error(f"Failed to find candidates for task '{task_title}': {error}")
            return []

    def find_available_candidates(self, n_results: int = 10) -> List[Dict[str, Any]]:
        """Fetch high-availability employees as a fallback candidate pool."""
        query = "high availability employees"
        logger.info(f"Generated fallback retrieval query: '{query}'")
        try:
            candidates = self.pipeline.retrieve_employees(query=query, n_results=n_results, filters={"availability": "High"})
            logger.info(f"Found {len(candidates)} available fallback candidate(s)")
            return candidates
        except Exception as error:
            logger.error(f"Failed to find available candidates: {error}")
            return []

    def format_candidates_for_prompt(self, candidates: List[Dict[str, Any]]) -> str:
        """Format candidate result dictionaries into a compact LLM-readable string."""
        if not candidates:
            return "No available candidates."

        formatted_lines: List[str] = []
        for index, candidate in enumerate(candidates, start=1):
            metadata = candidate.get("metadata") or {}
            candidate_name = metadata.get("name") or candidate.get("id", "")
            role = metadata.get("role", "")
            skills = metadata.get("skills", [])
            if isinstance(skills, str):
                skills = [skills]
            skills_text = ", ".join([str(skill).strip() for skill in skills if str(skill).strip()])
            experience = metadata.get("experience", "")
            availability = metadata.get("availability", "")

            formatted_lines.append(
                f"{index}. ID: {candidate.get('id', '')} | Name: {candidate_name} | Role: {role} | "
                f"Skills: {skills_text} | Experience: {experience} years | Availability: {availability}"
            )

        return "\n".join(formatted_lines)
