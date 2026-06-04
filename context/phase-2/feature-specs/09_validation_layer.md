# Feature Specification
# TaskForge AI — Phase 2
# Task 9: Validation Layer

Version: 1.0
Priority: High
Dependencies: Task 8 (Evaluation Layer)
Owner: AI Agent

---

# Implementation Boundary

This task implements the Phase 2 Validation Layer responsible for applying deterministic validation rules to generated workspace outputs and producing human-readable warnings.

This is a backend-only implementation. No LLM calls, no AI judges, no probabilistic components. All validation is deterministic and rule-based.

Do not integrate orchestration wiring, repair logic, or frontend changes in this task.

---

# Objective

Build a self-contained validation engine that accepts a completed `WorkspaceState` (containing a `SprintPlan` and `EvaluationSummary`) and returns a structured `ValidationResult` containing a `warnings` list and a `ValidationSummary`.

Each warning must conform to:

```json
{
  "type": "",
  "message": ""
}
```

---

# Success Criteria

- All five validation rules are applied deterministically from inputs
- No LLM calls are made at any point
- Each rule is independently callable and testable
- Warnings are human-readable and explainable
- Thresholds are defined in a single constants module
- Validation failures do not crash planning workflows
- Output conforms strictly to the defined models
- Proper logging using `utils/logger.py`

---

# Scope

## Included

- Five validation rules (one per risk type)
- Validation models in `models/validation/`
- Validation engine in `services/validation/`
- Unit tests in `tests/validation/`

## Excluded

- LLM-based evaluation
- Repair triggering
- API endpoint wiring
- Frontend changes
- Orchestration integration
- New workspace state mutations

---

# Architecture Rules

## Rule 1 — Deterministic Only

All validation logic must use conditional checks on existing data fields. No LLM calls, no external API calls, no probabilistic components.

## Rule 2 — Independent Rules

Each validation rule must be independently callable as a pure function or single-method class. No rule should depend on another rule's output.

## Rule 3 — Fail-Safe Execution

Any rule that encounters missing or malformed input must return an empty warnings list and log a warning. It must never raise an unhandled exception.

## Rule 4 — Reuse Existing Models

Use `models/workspace/sprint.py`, `models/workspace/task.py`, `models/workspace/warning.py`, and `models/workspace/evaluation.py` as inputs. Do not duplicate model definitions.

## Rule 5 — Single Validation Entry Point

All five rules are applied and assembled by a single `ValidationEngine.validate()` call.

---

# Thresholds

Defined in `services/validation/thresholds.py`:

```python
ASSIGNMENT_CONFIDENCE_LOW: float = 0.60     # per-task score below this triggers LOW_CONFIDENCE_ASSIGNMENT
SPRINT_BALANCE_POOR: float = 50.0           # sprint balance score below this triggers SPRINT_OVERLOAD
RETRIEVAL_PRECISION_POOR: float = 0.4       # retrieval precision score below this triggers LOW_CONFIDENCE_ASSIGNMENT
```

All thresholds are module-level constants. Do not scatter them across rule files.

---

# Inputs

The validation layer receives the following data from the orchestrator:

```python
@dataclass
class ValidationInput:
    sprint_plan: SprintPlan                            # from models/workspace/sprint.py
    evaluation: EvaluationSummary                      # from models/workspace/evaluation.py
    per_task_confidence: Dict[str, float]              # task_id -> assignment confidence score (0.0-1.0)
```

`per_task_confidence` is extracted from `EvaluationResult.assignment_confidence.per_task_scores` by the orchestrator before calling validation.

---

# Output Models

Create in `models/validation/`:

```
models/
└── validation/
    ├── __init__.py
    ├── inputs.py        # ValidationInput dataclass
    └── results.py       # ValidationWarning, ValidationSummary, ValidationResult
```

## `models/validation/inputs.py`

```python
from dataclasses import dataclass, field
from typing import Dict
from models.workspace.sprint import SprintPlan
from models.workspace.evaluation import EvaluationSummary


@dataclass
class ValidationInput:
    sprint_plan: SprintPlan
    evaluation: EvaluationSummary
    per_task_confidence: Dict[str, float] = field(default_factory=dict)
```

## `models/validation/results.py`

```python
from dataclasses import dataclass, field
from typing import List


@dataclass
class ValidationWarning:
    type: str       # warning type identifier (see Warning Types)
    message: str    # human-readable explanation


@dataclass
class ValidationSummary:
    total_warnings: int
    has_critical: bool          # True if any SPRINT_OVERLOAD or MISSING_DEPENDENCY warning exists
    rules_passed: List[str]     # names of rules that produced no warnings
    rules_failed: List[str]     # names of rules that produced at least one warning


@dataclass
class ValidationResult:
    warnings: List[ValidationWarning] = field(default_factory=list)
    summary: ValidationSummary = field(default_factory=lambda: ValidationSummary(
        total_warnings=0,
        has_critical=False,
        rules_passed=[],
        rules_failed=[],
    ))
```

---

# Warning Types

| Constant                    | `type` Value                  |
|-----------------------------|-------------------------------|
| Missing Dependency          | `MISSING_DEPENDENCY`          |
| Unassigned Task             | `UNASSIGNED_TASK`             |
| Missing QA Ownership        | `MISSING_QA_OWNERSHIP`        |
| Sprint Overload             | `SPRINT_OVERLOAD`             |
| Low Confidence Assignment   | `LOW_CONFIDENCE_ASSIGNMENT`   |

---

# Validation Rules

## Rule 1 — Missing Dependencies

File: `services/validation/rules/missing_dependency.py`

Detects tasks that declare dependencies on `task_id` values that do not exist in the sprint plan.

### Logic

```
all_task_ids = {task.task_id for sprint in plan.sprints for task in sprint.tasks}

for each task in all tasks:
    for dep_id in task.dependencies:
        if dep_id not in all_task_ids:
            emit warning
```

### Warning Format

```json
{
  "type": "MISSING_DEPENDENCY",
  "message": "Task '{task.title}' depends on '{dep_id}' which does not exist in the sprint plan."
}
```

One warning per missing dependency reference. A task with two broken dependency references produces two warnings.

### Interface

```python
class MissingDependencyRule:
    def validate(self, sprint_plan: SprintPlan) -> List[ValidationWarning]: ...
```

---

## Rule 2 — Unassigned Tasks

File: `services/validation/rules/unassigned_task.py`

Detects tasks where `assignee` is `None`, an empty string, or the literal `"UNASSIGNED"`.

### Logic

```
for each task in all tasks:
    if task.assignee is None or task.assignee.strip() in ("", "UNASSIGNED"):
        emit warning
```

### Warning Format

```json
{
  "type": "UNASSIGNED_TASK",
  "message": "Task '{task.title}' has no assignee."
}
```

One warning per unassigned task.

### Interface

```python
class UnassignedTaskRule:
    def validate(self, sprint_plan: SprintPlan) -> List[ValidationWarning]: ...
```

---

## Rule 3 — Missing QA Ownership

File: `services/validation/rules/missing_qa_ownership.py`

Detects sprints that contain no task with a QA-related title keyword but have more than one task. Sprints with one task or fewer are excluded (assumed to be a minimal or placeholder sprint).

### QA Keywords

```python
QA_KEYWORDS = {"qa", "test", "testing", "quality", "review", "validation", "bug", "fix"}
```

### Logic

```
for each sprint in plan.sprints:
    if len(sprint.tasks) <= 1:
        continue
    titles = {task.title.lower() for task in sprint.tasks}
    has_qa = any(keyword in title for title in titles for keyword in QA_KEYWORDS)
    if not has_qa:
        emit warning
```

### Warning Format

```json
{
  "type": "MISSING_QA_OWNERSHIP",
  "message": "Sprint '{sprint.title}' has no QA or testing task."
}
```

One warning per affected sprint.

### Interface

```python
class MissingQAOwnershipRule:
    def validate(self, sprint_plan: SprintPlan) -> List[ValidationWarning]: ...
```

---

## Rule 4 — Sprint Overload

File: `services/validation/rules/sprint_overload.py`

Detects poor sprint balance using the `sprint_balance` score from the evaluation summary.

### Threshold

```
SPRINT_BALANCE_POOR = 50.0
```

### Logic

```
if evaluation.sprint_balance < SPRINT_BALANCE_POOR:
    emit warning
```

### Warning Format

```json
{
  "type": "SPRINT_OVERLOAD",
  "message": "Sprint balance score is {score:.0f}/100, indicating uneven workload distribution across sprints."
}
```

One warning total (score-level, not per-sprint).

### Interface

```python
class SprintOverloadRule:
    def validate(
        self,
        sprint_plan: SprintPlan,
        evaluation: EvaluationSummary,
    ) -> List[ValidationWarning]: ...
```

---

## Rule 5 — Low Confidence Assignments

File: `services/validation/rules/low_confidence_assignment.py`

Detects individual tasks where assignment confidence falls below threshold, or where overall retrieval precision is poor.

### Thresholds

```
ASSIGNMENT_CONFIDENCE_LOW  = 0.60
RETRIEVAL_PRECISION_POOR   = 0.4
```

### Logic

```
# Per-task confidence check
for task_id, score in per_task_confidence.items():
    if score < ASSIGNMENT_CONFIDENCE_LOW:
        task = lookup task by task_id from sprint_plan
        emit warning

# Retrieval precision check
if evaluation.retrieval_precision < RETRIEVAL_PRECISION_POOR:
    emit warning
```

### Warning Formats

Per-task confidence warning:

```json
{
  "type": "LOW_CONFIDENCE_ASSIGNMENT",
  "message": "Task '{task.title}' has a low assignment confidence score ({score:.0%})."
}
```

Retrieval precision warning:

```json
{
  "type": "LOW_CONFIDENCE_ASSIGNMENT",
  "message": "Retrieval precision is low ({score:.0%}), which may reduce assignment accuracy."
}
```

### Interface

```python
class LowConfidenceAssignmentRule:
    def validate(
        self,
        sprint_plan: SprintPlan,
        evaluation: EvaluationSummary,
        per_task_confidence: Dict[str, float],
    ) -> List[ValidationWarning]: ...
```

---

# Validation Engine

File: `services/validation/validation_engine.py`

Responsibility: Apply all five rules and assemble a `ValidationResult`.

```python
class ValidationEngine:
    def __init__(self) -> None:
        self._missing_dependency = MissingDependencyRule()
        self._unassigned_task = UnassignedTaskRule()
        self._missing_qa = MissingQAOwnershipRule()
        self._sprint_overload = SprintOverloadRule()
        self._low_confidence = LowConfidenceAssignmentRule()

    def validate(self, inputs: ValidationInput) -> ValidationResult: ...
```

### Validation Workflow

```
1. Apply MissingDependencyRule       → List[ValidationWarning]
2. Apply UnassignedTaskRule          → List[ValidationWarning]
3. Apply MissingQAOwnershipRule      → List[ValidationWarning]
4. Apply SprintOverloadRule          → List[ValidationWarning]
5. Apply LowConfidenceAssignmentRule → List[ValidationWarning]
6. Merge all warnings
7. Build ValidationSummary
8. Return ValidationResult
```

Each rule is called independently inside a try/except block. If a rule raises an exception, log the error and continue. Never allow a single rule failure to crash the full validation pass.

### ValidationSummary Assembly

```python
CRITICAL_TYPES = {"SPRINT_OVERLOAD", "MISSING_DEPENDENCY"}

rules_failed = [rule_name for rule_name, warnings in rule_results if warnings]
rules_passed = [rule_name for rule_name, warnings in rule_results if not warnings]
has_critical = any(w.type in CRITICAL_TYPES for w in all_warnings)

summary = ValidationSummary(
    total_warnings=len(all_warnings),
    has_critical=has_critical,
    rules_passed=rules_passed,
    rules_failed=rules_failed,
)
```

---

# Folder Structure

```
models/
└── validation/
    ├── __init__.py
    ├── inputs.py                                # ValidationInput dataclass
    └── results.py                               # ValidationWarning, ValidationSummary, ValidationResult

services/
└── validation/
    ├── __init__.py
    ├── thresholds.py                            # All threshold constants
    ├── validation_engine.py                     # ValidationEngine — main entry point
    └── rules/
        ├── __init__.py
        ├── missing_dependency.py                # MissingDependencyRule
        ├── unassigned_task.py                   # UnassignedTaskRule
        ├── missing_qa_ownership.py              # MissingQAOwnershipRule
        ├── sprint_overload.py                   # SprintOverloadRule
        └── low_confidence_assignment.py         # LowConfidenceAssignmentRule

tests/
└── validation/
    ├── __init__.py
    ├── conftest.py                              # Shared fixtures
    ├── test_missing_dependency.py
    ├── test_unassigned_task.py
    ├── test_missing_qa_ownership.py
    ├── test_sprint_overload.py
    ├── test_low_confidence_assignment.py
    └── test_validation_engine.py
```

---

# Existing Model Integration

| Existing Model | Used By |
|---|---|
| `models/workspace/sprint.py:SprintPlan` | All five rules |
| `models/workspace/task.py:Task` | `MissingDependencyRule`, `UnassignedTaskRule`, `MissingQAOwnershipRule`, `LowConfidenceAssignmentRule` |
| `models/workspace/evaluation.py:EvaluationSummary` | `SprintOverloadRule`, `LowConfidenceAssignmentRule` |
| `models/workspace/warning.py:Warning` | Not reused — `ValidationWarning` is a simpler, purpose-built model |
| `models/workspace/workspace_state.py:WorkspaceState` | Consumed by orchestrator to build `ValidationInput`; not imported directly by validation rules |

The existing `Warning` dataclass in `models/workspace/warning.py` carries fields (`warning_id`, `code`, `severity`, `affected_entities`) that are not required by this layer. `ValidationWarning` uses only `type` and `message` per the specified format. The orchestrator is responsible for promoting `ValidationWarning` entries into full `Warning` objects if needed for workspace state storage.

---

# Testing Strategy

All tests use pure Python fixtures. No mocking of LLM services required.

## Unit Tests

### `test_missing_dependency.py`

```python
def test_valid_dependencies_produce_no_warnings()
def test_single_missing_dependency_produces_warning()
def test_multiple_missing_dependencies_on_same_task()
def test_task_with_no_dependencies_is_skipped()
def test_empty_sprint_plan_produces_no_warnings()
```

### `test_unassigned_task.py`

```python
def test_assigned_tasks_produce_no_warnings()
def test_none_assignee_produces_warning()
def test_empty_string_assignee_produces_warning()
def test_unassigned_literal_produces_warning()
def test_multiple_unassigned_tasks_produce_multiple_warnings()
```

### `test_missing_qa_ownership.py`

```python
def test_sprint_with_qa_task_produces_no_warning()
def test_sprint_without_qa_task_produces_warning()
def test_single_task_sprint_is_skipped()
def test_qa_keyword_in_title_is_detected()
def test_multiple_sprints_each_evaluated_independently()
```

### `test_sprint_overload.py`

```python
def test_balance_above_threshold_produces_no_warning()
def test_balance_below_threshold_produces_warning()
def test_balance_at_exact_threshold_produces_no_warning()
def test_warning_message_includes_score()
```

### `test_low_confidence_assignment.py`

```python
def test_high_confidence_scores_produce_no_warnings()
def test_score_below_threshold_produces_warning()
def test_retrieval_precision_below_threshold_produces_warning()
def test_both_task_and_retrieval_warnings_can_coexist()
def test_missing_task_id_in_plan_is_handled_safely()
```

### `test_validation_engine.py`

```python
def test_clean_plan_returns_empty_warnings()
def test_all_rules_applied_in_single_call()
def test_rule_failure_does_not_crash_engine()
def test_summary_total_matches_warning_count()
def test_has_critical_true_when_sprint_overload_present()
def test_has_critical_true_when_missing_dependency_present()
def test_has_critical_false_when_only_low_severity_warnings()
def test_rules_passed_and_failed_correctly_categorized()
```

## Test Fixtures

Define shared fixtures in `tests/validation/conftest.py`:

- `clean_sprint_plan` — two sprints, all tasks assigned, valid dependencies, QA task present
- `plan_with_missing_dependency` — one task referencing a non-existent `task_id` in dependencies
- `plan_with_unassigned_task` — one task with `assignee=None`
- `plan_with_no_qa_sprint` — two-task sprint with no QA-related title keywords
- `evaluation_good` — `EvaluationSummary` with `sprint_balance=80.0`, `retrieval_precision=0.8`, `assignment_confidence=0.75`
- `evaluation_poor` — `EvaluationSummary` with `sprint_balance=30.0`, `retrieval_precision=0.3`, `assignment_confidence=0.5`
- `per_task_confidence_high` — all tasks above `0.60`
- `per_task_confidence_low` — all tasks below `0.60`
- `validation_input_clean` — `ValidationInput` built from `clean_sprint_plan` + `evaluation_good` + `per_task_confidence_high`
- `validation_input_all_failing` — `ValidationInput` built from failing fixtures across all rules

---

# Logging Standards

Use `utils/logger.py` throughout.

```python
logger.info("Validation complete — %d warnings generated", len(warnings))
logger.warning("Rule %s received empty or malformed input, returning no warnings", rule_name)
logger.error("Rule %s raised an exception: %s. Skipping rule.", rule_name, error)
logger.debug("Rule %s produced warnings: %s", rule_name, warnings)
```

---

# Error Handling

```python
class ValidationError(Exception):
    """Base exception for validation errors."""

class RuleError(ValidationError):
    """Raised when an individual validation rule fails."""
```

- `RuleError` is caught at the `ValidationEngine` level.
- All other exceptions from individual rules are caught, logged, and skipped (zero warnings contributed from that rule).
- `ValidationError` may propagate to the orchestrator if the entire validation pipeline fails.

---

# Implementation Checklist

- [ ] Create `models/validation/__init__.py`
- [ ] Create `models/validation/inputs.py` with `ValidationInput`
- [ ] Create `models/validation/results.py` with `ValidationWarning`, `ValidationSummary`, `ValidationResult`
- [ ] Create `services/validation/thresholds.py` with all threshold constants
- [ ] Implement `MissingDependencyRule`
- [ ] Implement `UnassignedTaskRule`
- [ ] Implement `MissingQAOwnershipRule`
- [ ] Implement `SprintOverloadRule`
- [ ] Implement `LowConfidenceAssignmentRule`
- [ ] Implement `ValidationEngine` with fail-safe rule execution and summary assembly
- [ ] Write unit tests for all five rules
- [ ] Write unit tests for `ValidationEngine`
- [ ] Create `tests/validation/conftest.py` with shared fixtures
- [ ] Add logging to all rules and engine
- [ ] Confirm zero LLM calls exist in validation code

---

# Future Extensions (Out of Scope)

- Warning severity levels (`INFO`, `WARNING`, `CRITICAL`)
- Warning deduplication across multiple validation passes
- Per-sprint breakdown warnings in the UI
- Threshold configuration via environment variables
- Warning suppression rules for user-acknowledged risks
- Validation history tracking across workspace edits

---

# Acceptance Criteria

1. All five rules execute without any LLM call
2. Each rule is independently callable and testable
3. `ValidationEngine.validate()` returns a complete `ValidationResult`
4. A rule failure returns zero warnings for that rule, not an unhandled exception
5. All warnings conform to `{ type: "", message: "" }` format
6. `ValidationSummary.has_critical` is `True` when `SPRINT_OVERLOAD` or `MISSING_DEPENDENCY` warnings are present
7. All thresholds are defined exclusively in `services/validation/thresholds.py`
8. All unit tests pass
9. Logging captures validation outcomes and rule warnings
10. No forbidden patterns (LLM calls, AI judges, probabilistic logic) are present
