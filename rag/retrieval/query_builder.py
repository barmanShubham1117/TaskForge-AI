from __future__ import annotations

import re
from typing import List

from models.sprint_model import TaskPlan
from utils.logger import get_logger

logger = get_logger(__name__)

KNOWN_PROFILE_TERMS = {
    "agile",
    "airflow",
    "api",
    "api testing",
    "aws",
    "azure",
    "backend",
    "chroma",
    "chromadb",
    "ci",
    "ci cd",
    "cloud",
    "css",
    "cypress",
    "data",
    "devops",
    "docker",
    "etl",
    "express js",
    "fastapi",
    "figma",
    "frontend",
    "full stack",
    "github actions",
    "html",
    "java",
    "javascript",
    "jira",
    "kafka",
    "kubernetes",
    "langchain",
    "linux",
    "llamaindex",
    "llm",
    "llms",
    "mcp",
    "microservices",
    "mongodb",
    "monitoring",
    "next js",
    "node js",
    "owasp",
    "pandas",
    "playwright",
    "postgresql",
    "product",
    "prompt engineering",
    "pytest",
    "python",
    "qa",
    "rag",
    "react",
    "redis",
    "redux",
    "rest api",
    "rest apis",
    "scikit learn",
    "security",
    "selenium",
    "spark",
    "spring boot",
    "sql",
    "sqlalchemy",
    "tailwind css",
    "terraform",
    "test automation",
    "testing",
    "typescript",
    "ui",
    "ux",
    "vector databases",
    "vue js",
}

TERM_ALIASES = {
    "ci/cd": "ci cd",
    "e2e": "testing",
    "express.js": "express js",
    "next.js": "next js",
    "node.js": "node js",
    "rest": "rest api",
    "restful": "rest api",
    "scikit-learn": "scikit learn",
    "tailwind": "tailwind css",
    "tests": "testing",
    "vue.js": "vue js",
}


class TaskQueryBuilder:
    """Build deterministic employee retrieval queries from planner tasks."""

    def build_query(self, task: TaskPlan) -> str:
        fields = [task.title, task.description, task.epic_id]
        parts = [str(value).strip() for value in fields if str(value).strip()]
        query = " ".join(parts)

        if not query:
            logger.warning("Cannot build retrieval query for empty task fields: task_id=%s", task.id)
            raise ValueError("Cannot build query from empty task fields")

        logger.debug("Built retrieval query for task_id=%s", task.id)
        return query

    def extract_skill_terms(self, task: TaskPlan) -> List[str]:
        fields = [task.title, task.description, task.epic_id]
        query = " ".join(str(value).strip() for value in fields if str(value).strip())
        if not query:
            return []

        return extract_profile_terms(query)


def extract_profile_terms(text: str) -> List[str]:
    """Extract deterministic skill, role, and tooling terms from planning text."""
    normalized = _normalize(text)
    if not normalized:
        return []

    found_terms: list[str] = []
    for term in sorted(KNOWN_PROFILE_TERMS, key=lambda value: (-len(value), value)):
        if _contains_term(normalized, term):
            found_terms.append(term)

    for raw_alias, canonical in TERM_ALIASES.items():
        if _contains_term(_normalize(text), _normalize(raw_alias)) and canonical not in found_terms:
            found_terms.append(canonical)

    return _dedupe_preserving_order(found_terms)


def _contains_term(normalized_text: str, normalized_term: str) -> bool:
    return bool(re.search(rf"(^|\s){re.escape(normalized_term)}($|\s)", normalized_text))


def _dedupe_preserving_order(values: List[str]) -> List[str]:
    deduped: list[str] = []
    seen: set[str] = set()
    for value in values:
        if value not in seen:
            deduped.append(value)
            seen.add(value)
    return deduped


def _normalize(text: str) -> str:
    lowered = text.lower()
    for raw_alias, canonical in TERM_ALIASES.items():
        lowered = re.sub(
            rf"(?<![a-z0-9]){re.escape(raw_alias)}(?![a-z0-9])",
            canonical,
            lowered,
        )
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", lowered)).strip()
