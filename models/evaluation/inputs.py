from dataclasses import dataclass, field
from typing import Dict, List

from models.assignment import AssignmentBatchResult
from models.retrieval import TaskRetrievalResult
from models.workspace.sprint import SprintPlan


@dataclass
class EvaluationInput:
    sprint_plan: SprintPlan
    retrieval_results: List[TaskRetrievalResult]
    assignment_results: AssignmentBatchResult
    employee_story_points: Dict[str, int] = field(default_factory=dict)
    task_skills: Dict[str, List[str]] = field(default_factory=dict)
    employee_skills: Dict[str, List[str]] = field(default_factory=dict)
