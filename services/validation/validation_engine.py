from typing import Callable, List, Tuple

from models.validation.inputs import ValidationInput
from models.validation.results import ValidationResult, ValidationSummary, ValidationWarning
from services.validation.rules import (
    LowConfidenceAssignmentRule,
    MissingDependencyRule,
    MissingQAOwnershipRule,
    SprintOverloadRule,
    UnassignedTaskRule,
)
from utils.logger import get_logger

logger = get_logger(__name__)

CRITICAL_TYPES = {"SPRINT_OVERLOAD", "MISSING_DEPENDENCY"}


class ValidationError(Exception):
    """Base exception for validation errors."""


class RuleError(ValidationError):
    """Raised when an individual validation rule fails."""


class ValidationEngine:
    def __init__(self) -> None:
        self._missing_dependency = MissingDependencyRule()
        self._unassigned_task = UnassignedTaskRule()
        self._missing_qa = MissingQAOwnershipRule()
        self._sprint_overload = SprintOverloadRule()
        self._low_confidence = LowConfidenceAssignmentRule()

    def validate(self, inputs: ValidationInput) -> ValidationResult:
        try:
            rule_results = [
                (
                    "MissingDependencyRule",
                    self._safe_validate(
                        "MissingDependencyRule",
                        lambda: self._missing_dependency.validate(inputs.sprint_plan),
                    ),
                ),
                (
                    "UnassignedTaskRule",
                    self._safe_validate(
                        "UnassignedTaskRule",
                        lambda: self._unassigned_task.validate(inputs.sprint_plan),
                    ),
                ),
                (
                    "MissingQAOwnershipRule",
                    self._safe_validate(
                        "MissingQAOwnershipRule",
                        lambda: self._missing_qa.validate(inputs.sprint_plan),
                    ),
                ),
                (
                    "SprintOverloadRule",
                    self._safe_validate(
                        "SprintOverloadRule",
                        lambda: self._sprint_overload.validate(
                            inputs.sprint_plan,
                            inputs.evaluation,
                        ),
                    ),
                ),
                (
                    "LowConfidenceAssignmentRule",
                    self._safe_validate(
                        "LowConfidenceAssignmentRule",
                        lambda: self._low_confidence.validate(
                            inputs.sprint_plan,
                            inputs.evaluation,
                            inputs.per_task_confidence,
                        ),
                    ),
                ),
            ]
        except Exception as error:  # noqa: BLE001
            raise ValidationError("Validation pipeline failed before rule execution") from error

        warnings = _merge_warnings(rule_results)
        summary = _build_summary(rule_results, warnings)

        logger.info("Validation complete - %d warnings generated", len(warnings))
        return ValidationResult(warnings=warnings, summary=summary)

    def _safe_validate(
        self,
        rule_name: str,
        rule_call: Callable[[], List[ValidationWarning]],
    ) -> List[ValidationWarning]:
        try:
            return rule_call()
        except RuleError as error:
            logger.error("Rule %s raised an exception: %s. Skipping rule.", rule_name, error)
            return []
        except Exception as error:  # noqa: BLE001
            logger.error("Rule %s raised an exception: %s. Skipping rule.", rule_name, error)
            return []


def _merge_warnings(
    rule_results: List[Tuple[str, List[ValidationWarning]]],
) -> List[ValidationWarning]:
    return [
        warning
        for _, warnings in rule_results
        for warning in warnings
    ]


def _build_summary(
    rule_results: List[Tuple[str, List[ValidationWarning]]],
    warnings: List[ValidationWarning],
) -> ValidationSummary:
    rules_failed = [rule_name for rule_name, rule_warnings in rule_results if rule_warnings]
    rules_passed = [rule_name for rule_name, rule_warnings in rule_results if not rule_warnings]
    has_critical = any(warning.type in CRITICAL_TYPES for warning in warnings)

    return ValidationSummary(
        total_warnings=len(warnings),
        has_critical=has_critical,
        rules_passed=rules_passed,
        rules_failed=rules_failed,
    )
