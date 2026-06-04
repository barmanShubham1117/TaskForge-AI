from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List

from rag.retrieval.query_builder import extract_profile_terms
from utils.logger import get_logger

logger = get_logger(__name__)


@dataclass(frozen=True)
class TaskClassification:
    primary_category: str
    matched_terms: List[str]
    required_profile_terms: List[str]
    preferred_roles: List[str]
    acceptable_roles: List[str]


CATEGORY_INDICATORS: Dict[str, List[str]] = {
    "frontend": [
        "frontend",
        "client-side",
        "client side",
        "ui",
        "ux",
        "react",
        "next js",
        "next.js",
        "typescript",
        "javascript",
        "tailwind",
        "checkout flow",
        "login flow",
        "signup flow",
        "components",
        "embedded components",
    ],
    "backend": [
        "backend",
        "server-side",
        "server side",
        "api",
        "endpoint",
        "fastapi",
        "middleware",
        "jwt",
        "token validation",
        "session validation",
        "database",
        "migration",
        "webhook",
        "order creation",
        "signature verification",
        "idempotency",
    ],
    "qa": [
        "qa",
        "test",
        "tests",
        "testing",
        "unit test",
        "integration test",
        "end-to-end",
        "e2e",
        "playwright",
        "selenium",
        "cypress",
        "regression",
        "failure path",
        "happy path",
    ],
    "devops": [
        "devops",
        "ci",
        "ci/cd",
        "pipeline",
        "deployment",
        "secret manager",
        "secrets",
        "environment variables",
        ".env",
        "key vault",
        "terraform",
        "docker",
        "kubernetes",
        "github actions",
        "monitoring",
        "alerting",
        "logging",
    ],
    "cloud": [
        "cloud",
        "aws",
        "azure",
        "key vault",
        "secrets manager",
        "monitoring",
        "infrastructure",
    ],
    "security": [
        "security",
        "owasp",
        "pci",
        "compliance",
        "signature",
        "threat",
        "vulnerability",
        "fraud",
        "secret",
        "secrets",
        "auth",
        "authentication",
        "authorization",
    ],
    "ai": [
        "ai",
        "llm",
        "rag",
        "embedding",
        "vector",
        "prompt",
        "model",
        "agent",
    ],
    "data": [
        "data",
        "etl",
        "warehouse",
        "spark",
        "airflow",
        "analytics",
        "pandas",
        "sql",
    ],
    "design": [
        "design",
        "figma",
        "wireframe",
        "prototype",
        "usability",
    ],
    "product": [
        "product",
        "acceptance criteria",
        "roadmap",
        "stakeholder",
        "planning",
        "scope",
        "priority",
    ],
}

CATEGORY_PRECEDENCE = [
    "qa",
    "frontend",
    "backend",
    "devops",
    "cloud",
    "security",
    "ai",
    "data",
    "design",
    "product",
]

ROLE_MAPPINGS: Dict[str, Dict[str, List[str]]] = {
    "frontend": {
        "preferred": ["Frontend Engineer"],
        "acceptable": ["Senior Full Stack Engineer", "Full Stack Engineer", "UX Designer"],
    },
    "backend": {
        "preferred": ["Backend Engineer", "Senior Backend Engineer"],
        "acceptable": ["Senior Full Stack Engineer", "Full Stack Engineer", "AI Engineer"],
    },
    "qa": {
        "preferred": ["QA Engineer", "QA Automation Engineer"],
        "acceptable": ["Senior Full Stack Engineer", "Full Stack Engineer"],
    },
    "devops": {
        "preferred": ["DevOps Engineer", "Senior DevOps Engineer"],
        "acceptable": ["Cloud Engineer", "Security Engineer", "Senior Full Stack Engineer"],
    },
    "cloud": {
        "preferred": ["Cloud Engineer", "DevOps Engineer", "Senior DevOps Engineer"],
        "acceptable": ["Security Engineer", "Senior Full Stack Engineer"],
    },
    "security": {
        "preferred": ["Security Engineer"],
        "acceptable": ["Senior Backend Engineer", "Backend Engineer", "DevOps Engineer", "Senior DevOps Engineer"],
    },
    "ai": {
        "preferred": ["AI Engineer", "Senior AI Engineer"],
        "acceptable": ["Backend Engineer", "Senior Backend Engineer", "Data Scientist"],
    },
    "data": {
        "preferred": ["Data Engineer", "Data Scientist"],
        "acceptable": ["AI Engineer", "Senior AI Engineer", "Backend Engineer"],
    },
    "product": {
        "preferred": ["Product Manager", "Project Manager", "Business Analyst"],
        "acceptable": ["Senior Full Stack Engineer"],
    },
    "design": {
        "preferred": ["UX Designer"],
        "acceptable": ["Frontend Engineer", "Full Stack Engineer"],
    },
    "full_stack": {
        "preferred": ["Senior Full Stack Engineer", "Full Stack Engineer"],
        "acceptable": ["Frontend Engineer", "Backend Engineer", "Senior Backend Engineer"],
    },
    "unknown": {
        "preferred": [],
        "acceptable": [],
    },
}


class TaskClassifier:
    def classify(self, text: str) -> TaskClassification:
        normalized = _normalize(text)
        if not normalized:
            return _classification("unknown", [], [])

        matches_by_category = {
            category: _matched_indicators(normalized, indicators)
            for category, indicators in CATEGORY_INDICATORS.items()
        }

        frontend_count = len(matches_by_category["frontend"])
        backend_count = len(matches_by_category["backend"])
        if frontend_count >= 2 and backend_count >= 2:
            category = "full_stack"
            matched_terms = _dedupe(matches_by_category["frontend"] + matches_by_category["backend"])
            profile_terms = extract_profile_terms(text)
            logger.info("Task classified as %s; terms=%s", category, matched_terms)
            return _classification(category, matched_terms, profile_terms)

        dominant_category = _dominant_category(matches_by_category)
        if dominant_category:
            matched_terms = matches_by_category[dominant_category]
            profile_terms = extract_profile_terms(text)
            logger.info("Task classified as %s; terms=%s", dominant_category, matched_terms)
            return _classification(dominant_category, matched_terms, profile_terms)

        category = "unknown"
        matched_terms: List[str] = []
        for candidate_category in CATEGORY_PRECEDENCE:
            category_matches = matches_by_category[candidate_category]
            if category_matches:
                category = candidate_category
                matched_terms = category_matches
                break

        profile_terms = extract_profile_terms(text)
        logger.info("Task classified as %s; terms=%s", category, matched_terms)
        return _classification(category, matched_terms, profile_terms)


def _classification(
    category: str,
    matched_terms: List[str],
    profile_terms: List[str],
) -> TaskClassification:
    roles = ROLE_MAPPINGS[category]
    return TaskClassification(
        primary_category=category,
        matched_terms=matched_terms,
        required_profile_terms=profile_terms,
        preferred_roles=roles["preferred"],
        acceptable_roles=roles["acceptable"],
    )


def _matched_indicators(normalized_text: str, indicators: List[str]) -> List[str]:
    matched = []
    for indicator in indicators:
        normalized_indicator = _normalize(indicator)
        if re.search(rf"(^|\s){re.escape(normalized_indicator)}($|\s)", normalized_text):
            matched.append(normalized_indicator)
    return _dedupe(matched)


def _dominant_category(matches_by_category: Dict[str, List[str]]) -> str:
    counts = {
        category: len(matches)
        for category, matches in matches_by_category.items()
    }
    if not any(counts.values()):
        return ""

    precedence_winner = ""
    for category in CATEGORY_PRECEDENCE:
        if counts.get(category, 0) > 0:
            precedence_winner = category
            break

    best_category = max(counts, key=lambda category: counts[category])
    if best_category != precedence_winner and counts[best_category] >= counts[precedence_winner] + 2:
        return best_category
    return ""


def _normalize(text: str) -> str:
    lowered = text.lower()
    lowered = lowered.replace("next.js", "next js")
    lowered = lowered.replace("ci/cd", "ci cd")
    lowered = lowered.replace("e2e", "end to end")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", lowered)).strip()


def _dedupe(values: List[str]) -> List[str]:
    deduped = []
    seen = set()
    for value in values:
        if value not in seen:
            deduped.append(value)
            seen.add(value)
    return deduped


__all__ = ["TaskClassification", "TaskClassifier"]
