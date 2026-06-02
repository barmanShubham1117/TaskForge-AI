from dataclasses import dataclass, field
from typing import List


@dataclass
class ValidationWarning:
    type: str
    message: str


@dataclass
class ValidationSummary:
    total_warnings: int
    has_critical: bool
    rules_passed: List[str]
    rules_failed: List[str]


@dataclass
class ValidationResult:
    warnings: List[ValidationWarning] = field(default_factory=list)
    summary: ValidationSummary = field(
        default_factory=lambda: ValidationSummary(
            total_warnings=0,
            has_critical=False,
            rules_passed=[],
            rules_failed=[],
        )
    )
