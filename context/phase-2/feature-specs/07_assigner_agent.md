# Feature Specification
# TaskForge AI — Phase 2
# Task 7: Assigner Agent

Version: 1.0
Priority: Critical
Dependencies: Task 6 (Retriever Layer)
Owner: AI Agent

---

# Implementation Boundary

This task implements the Phase 2 Assigner Agent responsible for selecting the best assignee for each task from retrieved employee candidates and generating a concise reasoning summary.

This is a backend-only implementation. Do not integrate workload validation, confidence scoring, quality evaluation, assignment repair logic, or orchestration wiring in this task.

---

# Objective

Build a self-contained assignment pipeline that accepts a list of `TaskRetrievalResult` objects and returns structured assignment decisions with reasoning summaries.

Each result must conform to:

```json
{
  "task_id": "",
  "assignee": "",
  "reasoning_summary": ""
}
```

---

# Success Criteria

- Each task produces a structured assignment decision
- Assignee selection is deterministic and rule-based when possible
- Reasoning summaries are concise (1-2 sentences max)
- No chain-of-thought is exposed to the output
- All outputs conform to strict JSON schema
- LLM prompt contracts are explicit and versioned
- Fallback strategies handle edge cases (no candidates, ties)
- All components are independently testable
- Proper logging system using `utils/logger.py`

---

# Scope

## Included

- Candidate Evaluator
- Assignee Selector
- Assignment Reasoning Generator (LLM-based)
- Assignment models
- Prompt templates with version control
- Fallback strategies
- Unit tests
- Logging system

## Excluded

- Workload validation
- Confidence score computation
- Quality evaluation
- Assignment repair or rebalancing
- Task dependency resolution
- API endpoint wiring
- Frontend changes
- Multi-agent collaboration

---

# Architecture Rules

## Rule 1 — Single Responsibility

The Assigner Agent has exactly two responsibilities:

1. Select the best assignee from retrieved candidates
2. Generate a concise reasoning summary

Do not add workload tracking, quality scoring, or assignment validation.

## Rule 2 — Structured Outputs Only

All LLM calls must use structured output mode with JSON schema validation. No free-form text parsing.

## Rule 3 — No Chain-of-Thought Exposure

Reasoning summaries must be final, concise statements. Do not expose intermediate reasoning steps or confidence calculations.

## Rule 4 — Deterministic Selection When Possible

When a clear winner exists (highest combined_score by significant margin), select deterministically without LLM calls. Use LLM only for tie-breaking or complex trade-off decisions.

## Rule 5 — Reuse LLM Infrastructure

Use the existing `LLMService` from `services/llm_service.py`. Do not create new LLM clients or providers.

---

# Data Models

## Input

The assigner accepts `TaskRetrievalResult` objects from `models/retrieval.py`:

```python
@dataclass
class TaskRetrievalResult:
    task_id: str
    query_used: str
    candidates: List[RetrievalCandidate]
    retrieval_metadata: RetrievalMetadata

@dataclass
class RetrievalCandidate:
    employee_id: str
    name: str
    role: str
    skills: List[str]
    availability: str
    experience: int
    semantic_score: float
    skill_overlap_score: float
    combined_score: float
    metadata: Dict[str, Any]
```

No new input model is required.

---

## Output Models

Create in `models/assignment.py`:

```python
@dataclass
class AssignmentDecision:
    task_id: str
    assignee: str  # employee_id
    reasoning_summary: str
    selection_metadata: SelectionMetadata

@dataclass
class SelectionMetadata:
    selection_method: str  # "deterministic" | "llm_tiebreak" | "fallback"
    candidates_evaluated: int
    top_candidate_score: float
    score_margin: Optional[float]  # gap between 1st and 2nd place
    llm_used: bool

@dataclass
class AssignmentBatchResult:
    assignments: List[AssignmentDecision]
    total_tasks: int
    successful_assignments: int
    failed_task_ids: List[str]
```

### Field rules

- `assignee`: must be a valid `employee_id` from candidates
- `reasoning_summary`: 1-2 sentences max, no technical jargon
- `selection_method`: records how the decision was made
- `score_margin`: `top_candidate_score - second_candidate_score` if applicable
- `llm_used`: `True` if LLM was invoked for this assignment

---

# Component Specifications

## 1. Candidate Evaluator

File: `agents/assigner/candidate_evaluator.py`

Responsibility: Analyze retrieval candidates and determine if deterministic selection is possible.

### Evaluation logic

1. If `len(candidates) == 0`: return `EvaluationResult(needs_llm=False, method="fallback_unassigned")`
2. If `len(candidates) == 1`: return `EvaluationResult(needs_llm=False, method="deterministic", top_candidate=candidates[0])`
3. If `candidates[0].combined_score - candidates[1].combined_score >= 0.15`: return `EvaluationResult(needs_llm=False, method="deterministic", top_candidate=candidates[0])`
4. Otherwise: return `EvaluationResult(needs_llm=True, method="llm_tiebreak", top_candidates=candidates[:3])`

The threshold `0.15` represents a "clear winner" margin.

### Interface

```python
@dataclass
class EvaluationResult:
    needs_llm: bool
    method: str
    top_candidate: Optional[RetrievalCandidate] = None
    top_candidates: Optional[List[RetrievalCandidate]] = None
    score_margin: Optional[float] = None

class CandidateEvaluator:
    def evaluate(
        self,
        candidates: List[RetrievalCandidate],
        margin_threshold: float = 0.15,
    ) -> EvaluationResult: ...
```

---

## 2. Assignee Selector

File: `agents/assigner/assignee_selector.py`

Responsibility: Select the final assignee using deterministic rules or LLM tie-breaking.

### Selection strategies

#### Strategy 1: Deterministic

When `EvaluationResult.needs_llm == False`:

- Return `top_candidate.employee_id`
- No LLM call

#### Strategy 2: LLM Tie-Breaking

When `EvaluationResult.needs_llm == True`:

- Construct assignment prompt with top 3 candidates
- Call LLM with structured output schema
- Extract selected `employee_id` from response
- Validate selected ID exists in candidate list

#### Strategy 3: Fallback (No Candidates)

When `len(candidates) == 0`:

- Return `assignee = "UNASSIGNED"`
- Log warning

### Interface

```python
@dataclass
class SelectionResult:
    assignee: str  # employee_id or "UNASSIGNED"
    method: str
    llm_used: bool
    score_margin: Optional[float]

class AssigneeSelector:
    def __init__(self, llm_service: LLMService) -> None: ...

    def select(
        self,
        task_id: str,
        task_context: str,  # query_used from retrieval
        evaluation_result: EvaluationResult,
    ) -> SelectionResult: ...
```

---

## 3. Assignment Reasoning Generator

File: `agents/assigner/reasoning_generator.py`

Responsibility: Generate a concise, human-readable reasoning summary for the assignment decision.

### Generation rules

#### For deterministic assignments

Use template-based generation:

```
"Assigned to {name} ({role}) based on {primary_reason}."
```

Where `primary_reason` is:

- `"highest skill match"` if `skill_overlap_score >= 0.7`
- `"strong relevant experience"` if `experience >= 5`
- `"best overall fit"` otherwise

#### For LLM tie-breaking

Use LLM with structured output to generate summary:

- Input: task context, selected assignee, all evaluated candidates
- Output: single sentence reasoning (max 150 chars)
- No chain-of-thought exposure

#### For fallback (unassigned)

Return: `"No suitable candidates found. Manual assignment required."`

### Interface

```python
class ReasoningGenerator:
    def __init__(self, llm_service: LLMService) -> None: ...

    def generate(
        self,
        task_id: str,
        task_context: str,
        selection_result: SelectionResult,
        selected_candidate: Optional[RetrievalCandidate],
        all_candidates: List[RetrievalCandidate],
    ) -> str: ...
```

---

## 4. Assigner Agent Orchestrator

File: `agents/assigner_agent.py`

Responsibility: Coordinate evaluation, selection, and reasoning generation for a batch of tasks.

### Workflow

For each `TaskRetrievalResult`:

1. Evaluate candidates → `EvaluationResult`
2. Select assignee → `SelectionResult`
3. Generate reasoning → `reasoning_summary`
4. Assemble `AssignmentDecision`
5. Populate `SelectionMetadata`

Handle exceptions gracefully:

- Log errors per task
- Add `task_id` to `failed_task_ids`
- Continue processing remaining tasks

### Interface

```python
class AssignerAgent:
    def __init__(
        self,
        llm_service: LLMService,
        margin_threshold: float = 0.15,
    ) -> None: ...

    def assign_batch(
        self,
        retrieval_results: List[TaskRetrievalResult],
    ) -> AssignmentBatchResult: ...

    def assign_single(
        self,
        retrieval_result: TaskRetrievalResult,
    ) -> AssignmentDecision: ...
```

---

# Prompt Engineering

## Prompt Contract Structure

All LLM prompts must follow this structure:

```python
@dataclass
class PromptContract:
    version: str
    role: str
    task: str
    input_schema: str
    output_schema: str
    constraints: List[str]
    examples: List[Dict[str, str]]
```

Store prompt contracts in `agents/assigner/prompts/`.

---

## Tie-Breaking Assignment Prompt

File: `agents/assigner/prompts/tiebreak_assignment_v1.py`

```python
TIEBREAK_ASSIGNMENT_PROMPT_V1 = PromptContract(
    version="1.0",
    role="You are an expert sprint planning assistant specialized in task assignment.",
    task="Select the best employee for a task from multiple candidates with similar scores.",
    input_schema="""
{
  "task_id": "string",
  "task_description": "string",
  "candidates": [
    {
      "employee_id": "string",
      "name": "string",
      "role": "string",
      "skills": ["string"],
      "availability": "string",
      "experience": "integer",
      "combined_score": "float"
    }
  ]
}
""",
    output_schema="""
{
  "selected_employee_id": "string"
}
""",
    constraints=[
        "Select exactly one employee_id from the provided candidates",
        "Base decision on skills, availability, and experience",
        "Prefer candidates with higher availability",
        "Do not invent or modify employee_id values",
        "Return only the employee_id, no explanation"
    ],
    examples=[
        {
            "input": '{"task_id": "T1", "task_description": "Implement user authentication", "candidates": [{"employee_id": "E1", "name": "Alice", "role": "Backend Developer", "skills": ["Python", "FastAPI"], "availability": "High", "experience": 4, "combined_score": 0.82}, {"employee_id": "E2", "name": "Bob", "role": "Full Stack Developer", "skills": ["Python", "React"], "availability": "Medium", "experience": 6, "combined_score": 0.81}]}',
            "output": '{"selected_employee_id": "E1"}'
        }
    ]
)
```

---

## Reasoning Summary Prompt

File: `agents/assigner/prompts/reasoning_summary_v1.py`

```python
REASONING_SUMMARY_PROMPT_V1 = PromptContract(
    version="1.0",
    role="You are an expert sprint planning assistant specialized in generating assignment reasoning.",
    task="Generate a concise reasoning summary (1-2 sentences) for a task assignment decision.",
    input_schema="""
{
  "task_description": "string",
  "selected_employee": {
    "name": "string",
    "role": "string",
    "skills": ["string"],
    "experience": "integer"
  }
}
""",
    output_schema="""
{
  "reasoning_summary": "string"
}
""",
    constraints=[
        "Generate exactly 1-2 sentences (max 150 characters)",
        "Focus on key strengths: skills, experience, or availability",
        "Use plain language, no technical jargon",
        "Do not mention scores or rankings",
        "Start with 'Assigned to {name}'"
    ],
    examples=[
        {
            "input": '{"task_description": "Implement user authentication", "selected_employee": {"name": "Alice", "role": "Backend Developer", "skills": ["Python", "FastAPI", "Auth"], "experience": 4}}',
            "output": '{"reasoning_summary": "Assigned to Alice (Backend Developer) based on strong authentication expertise and Python skills."}'
        }
    ]
)
```

---

# Validation Logic

## Schema Validation

Use Pydantic or dataclass validation for all structured outputs.

### LLM Response Validator

File: `agents/assigner/validators.py`

```python
class AssignmentValidator:
    @staticmethod
    def validate_selected_employee(
        response: Dict[str, Any],
        valid_employee_ids: List[str],
    ) -> str:
        """Validate LLM selected employee_id exists in candidates."""
        selected_id = response.get("selected_employee_id")
        if not selected_id:
            raise ValidationError("Missing selected_employee_id in response")
        if selected_id not in valid_employee_ids:
            raise ValidationError(f"Invalid employee_id: {selected_id}")
        return selected_id

    @staticmethod
    def validate_reasoning_summary(response: Dict[str, Any]) -> str:
        """Validate reasoning summary length and format."""
        summary = response.get("reasoning_summary")
        if not summary:
            raise ValidationError("Missing reasoning_summary in response")
        if len(summary) > 150:
            raise ValidationError("Reasoning summary exceeds 150 characters")
        return summary
```

---

# Folder Structure

```
agents/
├── assigner_agent.py                    # Main orchestrator
├── assigner/
│   ├── __init__.py
│   ├── candidate_evaluator.py          # Evaluation logic
│   ├── assignee_selector.py            # Selection strategies
│   ├── reasoning_generator.py          # Summary generation
│   ├── validators.py                   # Schema validation
│   ├── prompts/
│   │   ├── __init__.py
│   │   ├── tiebreak_assignment_v1.py   # Tie-breaking prompt
│   │   └── reasoning_summary_v1.py     # Reasoning prompt
models/
└── assignment.py                        # Assignment models

tests/
└── assigner/
    ├── __init__.py
    ├── test_candidate_evaluator.py
    ├── test_assignee_selector.py
    ├── test_reasoning_generator.py
    └── test_assigner_agent.py
```

---

# Testing Strategy

## Unit Tests

### Test: Candidate Evaluator

File: `tests/assigner/test_candidate_evaluator.py`

```python
def test_single_candidate_deterministic()
def test_clear_winner_deterministic()
def test_close_scores_needs_llm()
def test_no_candidates_fallback()
def test_custom_margin_threshold()
```

### Test: Assignee Selector

File: `tests/assigner/test_assignee_selector.py`

```python
def test_deterministic_selection()
def test_llm_tiebreak_selection()
def test_fallback_unassigned()
def test_invalid_llm_response_handling()
def test_llm_selects_invalid_employee_id()
```

### Test: Reasoning Generator

File: `tests/assigner/test_reasoning_generator.py`

```python
def test_deterministic_reasoning_high_skill_match()
def test_deterministic_reasoning_high_experience()
def test_llm_reasoning_generation()
def test_fallback_reasoning()
def test_reasoning_length_validation()
```

### Test: Assigner Agent

File: `tests/assigner/test_assigner_agent.py`

```python
def test_assign_single_task()
def test_assign_batch_all_success()
def test_assign_batch_partial_failure()
def test_metadata_population()
def test_failed_task_ids_tracking()
```

---

## Integration Tests

Test with real `TaskRetrievalResult` objects:

1. End-to-end assignment with deterministic selection
2. End-to-end assignment with LLM tie-breaking
3. Batch processing with mixed selection methods
4. Error handling with malformed retrieval results

---

# Error Handling

## Error Types

```python
class AssignmentError(Exception):
    """Base exception for assignment errors."""

class CandidateEvaluationError(AssignmentError):
    """Error during candidate evaluation."""

class SelectionError(AssignmentError):
    """Error during assignee selection."""

class ReasoningGenerationError(AssignmentError):
    """Error during reasoning generation."""
```

## Fallback Behavior

- On evaluation error: log warning, assign to "UNASSIGNED"
- On selection error: log error, assign to "UNASSIGNED"
- On reasoning error: log error, use fallback template: `"Assigned to {name}."`
- Always populate `failed_task_ids` in batch results

---

# Logging Standards

Use `utils/logger.py` throughout.

### Log levels

- `INFO`: successful assignments, selection method used
- `WARNING`: tie-breaking invoked, fallback reasoning used
- `ERROR`: LLM failures, validation errors, unassigned tasks
- `DEBUG`: candidate scores, evaluation results

### Log messages

```python
logger.info(f"Task {task_id} assigned to {assignee} via {method}")
logger.warning(f"Task {task_id} requires LLM tie-breaking among {n} candidates")
logger.error(f"Failed to assign task {task_id}: {error}")
logger.debug(f"Evaluation result: {evaluation_result}")
```

---

# Performance Considerations

- Deterministic selection: ~1ms per task
- LLM tie-breaking: ~500-2000ms per task (depends on LLM provider)
- Batch processing: parallel candidate evaluation, sequential LLM calls
- Expected throughput: 50-100 tasks/minute with 20% LLM usage

---

# Implementation Checklist

- [ ] Create `models/assignment.py` with all output models
- [ ] Implement `CandidateEvaluator` with margin threshold logic
- [ ] Implement `AssigneeSelector` with deterministic and LLM strategies
- [ ] Implement `ReasoningGenerator` with template and LLM modes
- [ ] Create prompt contracts in `agents/assigner/prompts/`
- [ ] Implement `AssignerAgent` orchestrator with batch processing
- [ ] Create `validators.py` with schema validation
- [ ] Write unit tests for all components
- [ ] Write integration tests for end-to-end workflow
- [ ] Add logging to all components
- [ ] Document LLM prompt versions and update strategy
- [ ] Add error handling and fallback strategies

---

# Future Extensions (Out of Scope)

- Workload balancing across team members
- Multi-objective optimization (cost, velocity, quality)
- Learning from past assignment outcomes
- Team collaboration and pair programming assignments
- Dynamic margin threshold tuning
- Assignment explanation generation for stakeholders

---

# Acceptance Criteria

1. All tasks in a batch receive an assignment decision
2. Reasoning summaries are concise and human-readable
3. No chain-of-thought is exposed in outputs
4. Deterministic selection is used when appropriate (>70% of cases)
5. LLM responses are validated against strict schemas
6. Failed assignments are tracked and logged
7. All unit tests pass with >90% coverage
8. Integration tests pass with real retrieval data
9. Logging captures all critical events
10. No forbidden features (workload validation, confidence scoring) are implemented
