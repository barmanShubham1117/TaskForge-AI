# Validation Layer Unit Tests

This test suite covers the Phase 2 Validation Layer backend artifacts without
API endpoint wiring, orchestration integration, repair triggering, frontend
changes, or workspace state mutation.

## Test Files

- `tests/validation/test_missing_dependency.py`
- `tests/validation/test_unassigned_task.py`
- `tests/validation/test_missing_qa_ownership.py`
- `tests/validation/test_sprint_overload.py`
- `tests/validation/test_low_confidence_assignment.py`
- `tests/validation/test_validation_engine.py`

## Covered Scenarios

- Missing dependency references produce one `MISSING_DEPENDENCY` warning per
  broken dependency ID.
- Tasks with `None`, blank, or `UNASSIGNED` assignees produce
  `UNASSIGNED_TASK` warnings.
- Multi-task sprints without QA-related task titles produce
  `MISSING_QA_OWNERSHIP` warnings.
- Sprint balance scores below the configured threshold produce a single
  `SPRINT_OVERLOAD` warning.
- Per-task assignment confidence and retrieval precision checks produce
  `LOW_CONFIDENCE_ASSIGNMENT` warnings.
- `ValidationEngine.validate()` applies all five rules in one deterministic
  pass, isolates rule failures, and assembles `ValidationSummary` correctly.
- `has_critical` is limited to structural plan issues:
  `SPRINT_OVERLOAD` and `MISSING_DEPENDENCY`.

## Validation Boundary

The validation layer only reads `SprintPlan`, `EvaluationSummary`, and
per-task assignment confidence inputs. It does not call LLM services, retrieval
services, repair workflows, API routes, or frontend code.

## Run Commands

Run the validation test package:

```bash
python -m pytest tests/validation
```

Run the active backend suites:

```bash
python -m pytest tests/clarification tests/planner tests/retrieval tests/assigner tests/evaluation tests/validation
```

Latest verified validation result on 2026-06-02:

```txt
32 passed
```
