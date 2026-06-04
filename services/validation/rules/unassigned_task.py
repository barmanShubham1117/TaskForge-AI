from typing import List

from models.validation.results import ValidationWarning
from models.workspace.sprint import SprintPlan
from utils.logger import get_logger

logger = get_logger(__name__)

WARNING_TYPE = "UNASSIGNED_TASK"


class UnassignedTaskRule:
    def validate(self, sprint_plan: SprintPlan) -> List[ValidationWarning]:
        try:
            tasks = [task for sprint in sprint_plan.sprints for task in sprint.tasks]
            warnings: List[ValidationWarning] = []

            for task in tasks:
                assignee = task.assignee
                if assignee is None or assignee.strip() in ("", "UNASSIGNED"):
                    warnings.append(
                        ValidationWarning(
                            type=WARNING_TYPE,
                            message=f"Task '{task.title}' has no assignee.",
                        )
                    )

            logger.debug("Rule UnassignedTaskRule produced warnings: %s", warnings)
            return warnings
        except Exception as error:  # noqa: BLE001
            logger.warning(
                "Rule UnassignedTaskRule received empty or malformed input, returning no warnings: %s",
                error,
            )
            return []
