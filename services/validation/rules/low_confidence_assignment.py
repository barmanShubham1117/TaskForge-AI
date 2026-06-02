from typing import Dict, List

from models.validation.results import ValidationWarning
from models.workspace.evaluation import EvaluationSummary
from models.workspace.sprint import SprintPlan
from models.workspace.task import Task
from services.validation.thresholds import (
    ASSIGNMENT_CONFIDENCE_LOW,
    RETRIEVAL_PRECISION_POOR,
)
from utils.logger import get_logger

logger = get_logger(__name__)

WARNING_TYPE = "LOW_CONFIDENCE_ASSIGNMENT"


class LowConfidenceAssignmentRule:
    def validate(
        self,
        sprint_plan: SprintPlan,
        evaluation: EvaluationSummary,
        per_task_confidence: Dict[str, float],
    ) -> List[ValidationWarning]:
        try:
            task_lookup = _build_task_lookup(sprint_plan)
            retrieval_precision = evaluation.retrieval_precision
        except AttributeError as error:
            logger.warning(
                "Rule LowConfidenceAssignmentRule received empty or malformed input, returning no warnings: %s",
                error,
            )
            return []

        try:
            warnings: List[ValidationWarning] = []

            for task_id, score in per_task_confidence.items():
                if score >= ASSIGNMENT_CONFIDENCE_LOW:
                    continue

                task = task_lookup.get(task_id)
                if task is None:
                    logger.warning(
                        "Rule LowConfidenceAssignmentRule could not find task_id %s in sprint plan; skipping task warning",
                        task_id,
                    )
                    continue

                warnings.append(
                    ValidationWarning(
                        type=WARNING_TYPE,
                        message=(
                            f"Task '{task.title}' has a low assignment confidence score "
                            f"({score:.0%})."
                        ),
                    )
                )

            if retrieval_precision < RETRIEVAL_PRECISION_POOR:
                warnings.append(
                    ValidationWarning(
                        type=WARNING_TYPE,
                        message=(
                            f"Retrieval precision is low ({retrieval_precision:.0%}), "
                            "which may reduce assignment accuracy."
                        ),
                    )
                )

            logger.debug("Rule LowConfidenceAssignmentRule produced warnings: %s", warnings)
            return warnings
        except Exception as error:  # noqa: BLE001
            logger.warning(
                "Rule LowConfidenceAssignmentRule received empty or malformed input, returning no warnings: %s",
                error,
            )
            return []


def _build_task_lookup(sprint_plan: SprintPlan) -> Dict[str, Task]:
    return {
        task.task_id: task
        for sprint in sprint_plan.sprints
        for task in sprint.tasks
    }
