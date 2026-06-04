# Feature Specification
# TaskForge AI — Phase 2
# Task 8: Evaluation Layer

Version: 1.0
Priority: High
Dependencies: Task 5 (Planner Agent), Task 6 (Retriever Layer), Task 7 (Assigner Agent)
Owner: AI Agent

---

# Implementation Boundary

This task implements the Phase 2 Evaluation Layer responsible for generating deterministic planning quality metrics after sprint generation and assignment.

This is a backend-only implementation. No LLM calls, no AI judges, no agent-based evaluation. All scoring is deterministic and rule-based.

Do not integrate repair logic, validation warnings, or orchestration wiring in this task.

---

# Objective

Build a self-contained evaluation service that accepts a completed `SprintPlan` with assignments and retrieval metadata, and returns a structured `EvaluationResult` containing five quality metrics.

Each result must conform to:

```json
{
  "context_relevance": {},
  "assignment_confidence": {},
  "retrieval_precision": {},
  "sprint_balance": {},
  "workload_distribution": {}
}
```

---

# Success Criteria

- All five metrics are computed deterministically from inputs
- No LLM calls or AI judges are used at any point
- Each metric is independently computable and testable
- All scores are normalized to the range `[0.0, 1.0]` unless specified otherwise
- Sprint balance is normalized to `[0, 100]`
- Output conforms strictly to the defined models
- Evaluation failures do not crash planning workflows
- Proper logging using `utils/logger.py`

---

# Scope

## Included

- Five scoring functions (one per metric)
- Evaluation models in `models/evaluation/`
- Evaluation service in `services/evaluation/`
- Unit tests in `tests/evaluation/`

## Excluded

- LLM-based evaluation
- AI judging or scoring chains
- Repair triggering
- Warning generation
- API endpoint wiring
- Frontend changes
- Orchestration integration

---

# Architecture Rules

## Rule 1 — Deterministic Only

All metric computations must use arithmetic operations on existing data fields. No LLM calls, no external API calls, no probabilistic components.

## Rule 2 — Independent Scorers

Each metric scorer must be independently callable as a pure function or a single-method class. No scorer should depend on another scorer's output.

## Rule 3 — Fail-Safe Evaluation

Any scorer that encounters missing data must return a neutral score (0.5 for `[0.0, 1.0]` range, 50 for `[0, 100]` range) and log a warning. It must never raise an unhandled exception.

## Rule 4 — Reuse Existing Models

Use `models/workspace/sprint.py`, `models/workspace/task.py`, `models/retrieval.py`, and `models/assignment.py` as inputs. Do not duplicate model definitions.

## Rule 5 — Single Evaluation Entry Point

All five metrics are computed and assembled by a single `EvaluationService.evaluate()` call.

---

# Inputs

The evaluation layer receives the following data assembled by the orchestrator:

```python
@dataclass
class EvaluationInput:
    sprint_plan: SprintPlan                        # from models/workspace/sprint.py
    retrieval_results: List[TaskRetrievalResult]   # from models/retrieval.py
    assignment_results: AssignmentBatchResult      # from models/assignment.py
    employee_story_points: Dict[str, int]          # employee_id -> total assigned story points
    task_skills: Dict[str, List[str]]              # task_id -> required skills list
    employee_skills: Dict[str, List[str]]          # employee_id -> skills list
```

`employee_story_points`, `task_skills`, and `employee_skills` are computed by the orchestrator before calling evaluation.

---

# Output Models

Create in `models/evaluation/`:

```
models/
└── evaluation/
    ├── __init__.py
    ├── inputs.py
    └── results.py
```

## `models/evaluation/inputs.py`

```python
from dataclasses import dataclass, field
from typing import Dict, List
from models.workspace.sprint import SprintPlan
from models.retrieval import TaskRetrievalResult
from models.assignment import AssignmentBatchResult


@dataclass
class EvaluationInput:
    sprint_plan: SprintPlan
    retrieval_results: List[TaskRetrievalResult]
    assignment_results: AssignmentBatchResult
    employee_story_points: Dict[str, int] = field(default_factory=dict)
    task_skills: Dict[str, List[str]] = field(default_factory=dict)
    employee_skills: Dict[str, List[str]] = field(default_factory=dict)
```

## `models/evaluation/results.py`

```python
from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class ContextRelevanceResult:
    score: float                          # 0.0 - 1.0
    per_task_scores: Dict[str, float]     # task_id -> score
    tasks_evaluated: int
    mean_semantic_score: float


@dataclass
class AssignmentConfidenceResult:
    score: float                          # 0.0 - 1.0, weighted composite
    per_task_scores: Dict[str, float]     # task_id -> score
    skill_match_contribution: float       # weighted component (40%)
    retrieval_score_contribution: float   # weighted component (30%)
    workload_balance_contribution: float  # weighted component (20%)
    historical_fit_contribution: float    # weighted component (10%)


@dataclass
class RetrievalPrecisionResult:
    score: float                          # 0.0 - 1.0
    relevant_chunks: int
    retrieved_chunks: int


@dataclass
class SprintBalanceResult:
    score: float                          # 0 - 100
    per_sprint_points: Dict[str, int]     # sprint_id -> total story points
    max_points: int
    min_points: int
    mean_points: float


@dataclass
class WorkloadDistributionResult:
    score: float                          # standard deviation of story points
    per_employee_points: Dict[str, int]   # employee_id -> total story points
    mean_points: float
    std_dev: float


@dataclass
class EvaluationResult:
    context_relevance: ContextRelevanceResult
    assignment_confidence: AssignmentConfidenceResult
    retrieval_precision: RetrievalPrecisionResult
    sprint_balance: SprintBalanceResult
    workload_distribution: WorkloadDistributionResult
```

---

# Metric Specifications

## 1. Context Relevance

File: `services/evaluation/context_relevance.py`

Measures the retrieval usefulness for each task. Derived from the `semantic_score` of the top retrieved candidate per task.

### Formula

```
per_task_score(task_id) = top_candidate.semantic_score
                          OR 0.0 if no candidates

context_relevance_score = mean(per_task_scores.values())
```

### Scoring Rules

- Use `candidates[0].semantic_score` (the highest-ranked candidate after retrieval).
- If `candidates` is empty for a task, score that task as `0.0`.
- Final score is the arithmetic mean across all evaluated tasks.
- Score range: `[0.0, 1.0]`.

### Interface

```python
class ContextRelevanceScorer:
    def score(
        self,
        retrieval_results: List[TaskRetrievalResult],
    ) -> ContextRelevanceResult: ...
```

---

## 2. Assignment Confidence

File: `services/evaluation/assignment_confidence.py`

Measures assignment quality using a weighted composite of four factors.

### Weights

| Component         | Weight |
|-------------------|--------|
| Skill Match       | 40%    |
| Retrieval Score   | 30%    |
| Workload Balance  | 20%    |
| Historical Fit    | 10%    |

### Component Formulas

#### Skill Match (40%)

```
required_skills = task_skills.get(task_id, [])
assigned_skills = employee_skills.get(assignee, [])

if len(required_skills) == 0:
    skill_match = 1.0  # neutral — no skill requirement specified
else:
    matched = len(set(required_skills) & set(assigned_skills))
    skill_match = matched / len(required_skills)
    skill_match = min(skill_match, 1.0)
```

#### Retrieval Score (30%)

```
retrieval_score = top_candidate.combined_score
                  OR 0.0 if assignee is "UNASSIGNED"
```

Use `combined_score` from the `RetrievalCandidate` matching the assigned `employee_id`.

#### Workload Balance (20%)

```
total_points = sum(employee_story_points.values()) or 1
assigned_points = employee_story_points.get(assignee, 0)
expected_share = total_points / max(len(employee_story_points), 1)

workload_balance = 1.0 - abs(assigned_points - expected_share) / max(expected_share, 1)
workload_balance = max(0.0, workload_balance)
```

#### Historical Fit (10%)

```
historical_fit = candidate.metadata.get("historical_fit", 0.5)
```

Use `0.5` as a neutral default if `historical_fit` is absent from candidate metadata. This allows future enrichment without breaking scoring.

### Per-Task Composite

```
per_task_score = (
    0.40 * skill_match
  + 0.30 * retrieval_score
  + 0.20 * workload_balance
  + 0.10 * historical_fit
)
```

### Final Score

```
assignment_confidence_score = mean(per_task_scores.values())
```

### Interface

```python
class AssignmentConfidenceScorer:
    def score(
        self,
        retrieval_results: List[TaskRetrievalResult],
        assignment_results: AssignmentBatchResult,
        employee_story_points: Dict[str, int],
        task_skills: Dict[str, List[str]],
        employee_skills: Dict[str, List[str]],
    ) -> AssignmentConfidenceResult: ...
```

---

## 3. Retrieval Precision

File: `services/evaluation/retrieval_precision.py`

Measures the ratio of relevant retrieved chunks to total retrieved chunks.

### Relevance Threshold

A retrieved candidate is considered **relevant** if:

```
candidate.combined_score >= 0.5
```

### Formula

```
relevant_chunks = count of candidates where combined_score >= 0.5
retrieved_chunks = total candidates across all retrieval results

retrieval_precision = relevant_chunks / retrieved_chunks
                      OR 0.0 if retrieved_chunks == 0
```

### Interface

```python
class RetrievalPrecisionScorer:
    def score(
        self,
        retrieval_results: List[TaskRetrievalResult],
        relevance_threshold: float = 0.5,
    ) -> RetrievalPrecisionResult: ...
```

---

## 4. Sprint Balance

File: `services/evaluation/sprint_balance.py`

Measures how evenly story points are distributed across sprints. Normalized to `[0, 100]`.

### Formula

```
per_sprint_points[sprint_id] = sum(task.story_points for task in sprint.tasks)

max_points = max(per_sprint_points.values())
min_points = min(per_sprint_points.values())
mean_points = mean(per_sprint_points.values())

if max_points == 0:
    score = 100  # no work, perfectly balanced by definition

else:
    imbalance_ratio = (max_points - min_points) / max_points
    score = round((1.0 - imbalance_ratio) * 100)
    score = max(0, min(100, score))
```

A score of `100` means all sprints have equal story points. A score of `0` means the entire workload is in one sprint.

### Interface

```python
class SprintBalanceScorer:
    def score(
        self,
        sprint_plan: SprintPlan,
    ) -> SprintBalanceResult: ...
```

---

## 5. Workload Distribution

File: `services/evaluation/workload_distribution.py`

Measures employee allocation fairness using standard deviation of assigned story points.

### Formula

```
points = list(employee_story_points.values())

mean_points = mean(points) if points else 0.0
std_dev = population_std_dev(points) if len(points) > 1 else 0.0
```

Use `statistics.pstdev()` (population standard deviation, not sample).

### Score Field

The `score` field on `WorkloadDistributionResult` is the raw `std_dev` value. Lower is better.

Unlike the other metrics, this is not normalized to `[0.0, 1.0]`. The raw std dev is the most actionable value for the validation and repair layers.

### Interface

```python
class WorkloadDistributionScorer:
    def score(
        self,
        employee_story_points: Dict[str, int],
    ) -> WorkloadDistributionResult: ...
```

---

# Evaluation Service

File: `services/evaluation/evaluation_service.py`

Responsibility: Assemble all five scorers and return a single `EvaluationResult`.

```python
class EvaluationService:
    def __init__(self) -> None:
        self._context_relevance = ContextRelevanceScorer()
        self._assignment_confidence = AssignmentConfidenceScorer()
        self._retrieval_precision = RetrievalPrecisionScorer()
        self._sprint_balance = SprintBalanceScorer()
        self._workload_distribution = WorkloadDistributionScorer()

    def evaluate(self, inputs: EvaluationInput) -> EvaluationResult: ...
```

### Evaluation Workflow

```
1. Score context relevance     → ContextRelevanceResult
2. Score assignment confidence → AssignmentConfidenceResult
3. Score retrieval precision   → RetrievalPrecisionResult
4. Score sprint balance        → SprintBalanceResult
5. Score workload distribution → WorkloadDistributionResult
6. Assemble and return EvaluationResult
```

Each scorer is called independently. If a scorer raises an exception, log the error and substitute a neutral fallback result for that metric. Never allow a single scorer failure to crash the full evaluation.

### Fallback Neutral Results

| Metric                  | Fallback Score         |
|-------------------------|------------------------|
| Context Relevance       | `score = 0.5`          |
| Assignment Confidence   | `score = 0.5`          |
| Retrieval Precision     | `score = 0.5`          |
| Sprint Balance          | `score = 50`           |
| Workload Distribution   | `score = 0.0` (std dev)|

---

# Folder Structure

```
models/
└── evaluation/
    ├── __init__.py
    ├── inputs.py                          # EvaluationInput dataclass
    └── results.py                         # All result dataclasses + EvaluationResult

services/
└── evaluation/
    ├── __init__.py
    ├── evaluation_service.py              # EvaluationService — main entry point
    ├── context_relevance.py               # ContextRelevanceScorer
    ├── assignment_confidence.py           # AssignmentConfidenceScorer
    ├── retrieval_precision.py             # RetrievalPrecisionScorer
    ├── sprint_balance.py                  # SprintBalanceScorer
    └── workload_distribution.py           # WorkloadDistributionScorer

tests/
└── evaluation/
    ├── __init__.py
    ├── test_context_relevance.py
    ├── test_assignment_confidence.py
    ├── test_retrieval_precision.py
    ├── test_sprint_balance.py
    ├── test_workload_distribution.py
    └── test_evaluation_service.py
```

---

# Testing Strategy

All tests use pure Python fixtures. No mocking of LLM services required.

## Unit Tests

### `test_context_relevance.py`

```python
def test_single_task_uses_top_candidate_score()
def test_mean_score_across_multiple_tasks()
def test_empty_candidates_scores_zero()
def test_mixed_empty_and_populated_candidates()
```

### `test_assignment_confidence.py`

```python
def test_full_skill_match_scores_1()
def test_no_skill_match_scores_0()
def test_partial_skill_match()
def test_no_required_skills_is_neutral()
def test_unassigned_task_scores_low()
def test_workload_balance_component_overloaded_employee()
def test_workload_balance_component_even_distribution()
def test_historical_fit_defaults_to_neutral()
def test_weighted_composite_formula()
```

### `test_retrieval_precision.py`

```python
def test_all_candidates_above_threshold()
def test_no_candidates_above_threshold()
def test_mixed_relevance()
def test_empty_retrieval_results_returns_zero()
def test_custom_relevance_threshold()
```

### `test_sprint_balance.py`

```python
def test_equal_sprints_scores_100()
def test_all_work_in_one_sprint_scores_0()
def test_partial_imbalance()
def test_empty_sprint_plan()
def test_zero_story_points_all_sprints()
```

### `test_workload_distribution.py`

```python
def test_equal_distribution_std_dev_zero()
def test_single_employee()
def test_high_imbalance_high_std_dev()
def test_empty_employee_map()
def test_population_std_dev_used()
```

### `test_evaluation_service.py`

```python
def test_evaluate_returns_all_five_metrics()
def test_scorer_failure_returns_neutral_fallback()
def test_evaluate_with_minimal_valid_input()
def test_result_conforms_to_output_contract()
```

## Test Fixtures

Define shared fixtures in `tests/evaluation/conftest.py`:

- `minimal_sprint_plan` — one sprint, two tasks, 3 and 5 story points
- `balanced_sprint_plan` — two sprints with equal points
- `imbalanced_sprint_plan` — two sprints with 2 and 10 story points
- `task_retrieval_results_with_candidates` — two tasks, two candidates each
- `task_retrieval_results_empty` — two tasks, no candidates
- `assignment_batch_result` — assignments matching retrieval fixtures
- `evaluation_input_complete` — full `EvaluationInput` from above fixtures

---

# Logging Standards

Use `utils/logger.py` throughout.

```python
logger.info(f"Evaluation complete — context_relevance={score:.3f}")
logger.warning(f"Scorer {scorer_name} received empty input, returning neutral score")
logger.error(f"Scorer {scorer_name} failed: {error}. Using fallback.")
logger.debug(f"Per-task scores: {per_task_scores}")
```

---

# Error Handling

```python
class EvaluationError(Exception):
    """Base exception for evaluation errors."""

class ScorerError(EvaluationError):
    """Raised when an individual scorer fails."""
```

- `ScorerError` is caught at the `EvaluationService` level.
- All other exceptions from individual scorers are caught, logged, and result in neutral fallback scores.
- `EvaluationError` may propagate to the orchestrator if the entire evaluation pipeline fails.

---

# Existing Model Integration

| Existing Model                        | Used By                                              |
|---------------------------------------|------------------------------------------------------|
| `models/workspace/sprint.py:SprintPlan` | `SprintBalanceScorer`                              |
| `models/workspace/task.py:Task`       | `SprintBalanceScorer` (story_points, assignee)       |
| `models/retrieval.py:TaskRetrievalResult` | `ContextRelevanceScorer`, `RetrievalPrecisionScorer`, `AssignmentConfidenceScorer` |
| `models/retrieval.py:RetrievalCandidate` | All scorers that need per-candidate fields          |
| `models/assignment.py:AssignmentBatchResult` | `AssignmentConfidenceScorer`                  |
| `models/workspace/evaluation.py:EvaluationSummary` | Extend or replace in Phase 2 with `EvaluationResult` |

The existing `EvaluationSummary` dataclass in `models/workspace/evaluation.py` contains flat float fields. The new `EvaluationResult` uses structured sub-results per metric. Update `models/workspace/evaluation.py` to import and re-export `EvaluationResult` from `models/evaluation/results.py` for backward compatibility.

---

# Implementation Checklist

- [ ] Create `models/evaluation/__init__.py`
- [ ] Create `models/evaluation/inputs.py` with `EvaluationInput`
- [ ] Create `models/evaluation/results.py` with all result dataclasses
- [ ] Implement `ContextRelevanceScorer`
- [ ] Implement `AssignmentConfidenceScorer`
- [ ] Implement `RetrievalPrecisionScorer`
- [ ] Implement `SprintBalanceScorer`
- [ ] Implement `WorkloadDistributionScorer`
- [ ] Implement `EvaluationService` with fail-safe orchestration
- [ ] Update `models/workspace/evaluation.py` to reference new models
- [ ] Write unit tests for all five scorers
- [ ] Write unit tests for `EvaluationService`
- [ ] Create `tests/evaluation/conftest.py` with shared fixtures
- [ ] Add logging to all scorers and service
- [ ] Confirm zero LLM calls exist in evaluation code

---

# Future Extensions (Out of Scope)

- Trend tracking across multiple evaluation runs
- Per-sprint confidence breakdown
- Assignment confidence thresholds triggering repair
- UI evaluation dashboard rendering
- Weighted scoring configuration via environment variables
- Historical fit enrichment from past sprint outcomes

---

# Acceptance Criteria

1. All five metrics are computed without any LLM call
2. Each scorer is independently callable and testable
3. `EvaluationService.evaluate()` returns a complete `EvaluationResult`
4. A scorer failure returns a neutral fallback, not an unhandled exception
5. Sprint balance score is in range `[0, 100]`
6. All other scores are in range `[0.0, 1.0]` except workload distribution (raw std dev)
7. All unit tests pass
8. Logging captures evaluation outcomes and scorer warnings
9. No forbidden patterns (LLM calls, AI judges, agent-based evaluation) are present
