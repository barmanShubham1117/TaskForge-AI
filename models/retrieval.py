from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class RetrievalCandidate:
    employee_id: str
    name: str
    role: str
    skills: List[str]
    availability: str
    experience: int
    semantic_score: float
    skill_overlap_score: float
    combined_score: float
    metadata: Dict[str, Any]


@dataclass
class RetrievalMetadata:
    top_k_requested: int
    top_k_returned: int
    filters_applied: Dict[str, Any]
    collection_name: str


@dataclass
class TaskRetrievalResult:
    task_id: str
    query_used: str
    candidates: List[RetrievalCandidate]
    retrieval_metadata: RetrievalMetadata


@dataclass
class RetrievalBatchResult:
    results: List[TaskRetrievalResult] = field(default_factory=list)
    total_tasks: int = 0
    successful_retrievals: int = 0
    failed_task_ids: List[str] = field(default_factory=list)
