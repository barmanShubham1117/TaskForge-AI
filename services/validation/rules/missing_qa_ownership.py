from typing import List

from models.validation.results import ValidationWarning
from models.workspace.sprint import SprintPlan
from utils.logger import get_logger

logger = get_logger(__name__)

WARNING_TYPE = "MISSING_QA_OWNERSHIP"
QA_KEYWORDS = {"qa", "test", "testing", "quality", "review", "validation", "bug", "fix"}


class MissingQAOwnershipRule:
    def validate(self, sprint_plan: SprintPlan) -> List[ValidationWarning]:
        try:
            warnings: List[ValidationWarning] = []

            for sprint in sprint_plan.sprints:
                if len(sprint.tasks) <= 1:
                    continue

                titles = [task.title.lower() for task in sprint.tasks]
                has_qa = any(keyword in title for title in titles for keyword in QA_KEYWORDS)

                if not has_qa:
                    warnings.append(
                        ValidationWarning(
                            type=WARNING_TYPE,
                            message=f"Sprint '{sprint.title}' has no QA or testing task.",
                        )
                    )

            logger.debug("Rule MissingQAOwnershipRule produced warnings: %s", warnings)
            return warnings
        except Exception as error:  # noqa: BLE001
            logger.warning(
                "Rule MissingQAOwnershipRule received empty or malformed input, returning no warnings: %s",
                error,
            )
            return []
