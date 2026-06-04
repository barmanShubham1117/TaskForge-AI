from dataclasses import dataclass, field
from typing import Dict

from models.workspace.evaluation import EvaluationSummary
from models.workspace.sprint import SprintPlan


@dataclass
class ValidationInput:
    sprint_plan: SprintPlan
    evaluation: EvaluationSummary
    per_task_confidence: Dict[str, float] = field(default_factory=dict)
