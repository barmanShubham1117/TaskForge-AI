from typing import List

from models.validation.results import ValidationWarning
from models.workspace.evaluation import EvaluationSummary
from models.workspace.sprint import SprintPlan
from services.validation.thresholds import SPRINT_BALANCE_POOR
from utils.logger import get_logger

logger = get_logger(__name__)

WARNING_TYPE = "SPRINT_OVERLOAD"


class SprintOverloadRule:
    def validate(
        self,
        sprint_plan: SprintPlan,
        evaluation: EvaluationSummary,
    ) -> List[ValidationWarning]:
        try:
            _ = sprint_plan.sprints
            score = evaluation.sprint_balance
        except AttributeError as error:
            logger.warning(
                "Rule SprintOverloadRule received empty or malformed input, returning no warnings: %s",
                error,
            )
            return []

        try:
            if score < SPRINT_BALANCE_POOR:
                warnings = [
                    ValidationWarning(
                        type=WARNING_TYPE,
                        message=(
                            f"Sprint balance score is {score:.0f}/100, indicating uneven workload "
                            "distribution across sprints."
                        ),
                    )
                ]
            else:
                warnings = []

            logger.debug("Rule SprintOverloadRule produced warnings: %s", warnings)
            return warnings
        except Exception as error:  # noqa: BLE001
            logger.warning(
                "Rule SprintOverloadRule received empty or malformed input, returning no warnings: %s",
                error,
            )
            return []
