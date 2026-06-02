from typing import List

from models.validation.results import ValidationWarning
from models.workspace.sprint import SprintPlan
from utils.logger import get_logger

logger = get_logger(__name__)

WARNING_TYPE = "MISSING_DEPENDENCY"


class MissingDependencyRule:
    def validate(self, sprint_plan: SprintPlan) -> List[ValidationWarning]:
        try:
            sprints = sprint_plan.sprints
        except AttributeError:
            logger.warning(
                "Rule MissingDependencyRule received empty or malformed input, returning no warnings"
            )
            return []

        try:
            tasks = [task for sprint in sprints for task in sprint.tasks]
            all_task_ids = {task.task_id for task in tasks}
            warnings: List[ValidationWarning] = []

            for task in tasks:
                for dependency_id in task.dependencies:
                    if dependency_id not in all_task_ids:
                        warnings.append(
                            ValidationWarning(
                                type=WARNING_TYPE,
                                message=(
                                    f"Task '{task.title}' depends on '{dependency_id}' "
                                    "which does not exist in the sprint plan."
                                ),
                            )
                        )

            logger.debug("Rule MissingDependencyRule produced warnings: %s", warnings)
            return warnings
        except Exception as error:  # noqa: BLE001
            logger.warning(
                "Rule MissingDependencyRule received empty or malformed input, returning no warnings: %s",
                error,
            )
            return []
