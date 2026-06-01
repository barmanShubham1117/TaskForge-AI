# Feature Specification
# TaskForge AI — Phase 2
# Task 5: Planner Agent (Backend)

Version: 1.0
Priority: Critical
Dependencies: Task 1 (Contracts), Task 4 (Clarification Engine Backend)
Owner: AI Agent

---

# Implementation Boundary

This task implements the backend `PlannerAgent` responsible for transforming transcript context and clarification artifacts into a complete sprint plan structure.

This is a Phase 2 backend implementation only. Do not integrate employee assignment, retrieval, evaluation, validation repair, or orchestration responsibilities in this task.

---

# Objective

Build `PlannerAgent` to generate structured sprint planning output from two inputs:
- `transcript` text
- `clarification_artifacts`

The agent must return a deterministic JSON object with all required plan components and schema validation.

---

# Success Criteria

- Generate epics, tasks, sprint groups, priorities, dependencies, and story points
- Use transcript and clarification artifacts only
- Output is JSON only, with no extra prose
- Output follows a deterministic schema
- Invalid schema responses trigger one retry with the same prompt
- `PlannerAgent` does not assign employees, perform retrieval, evaluate quality, validate output beyond schema, or repair output
- Prompt contract is defined and respected
- Validation logic is implemented in service layer

---

# Scope

## Included

- `PlannerAgent` core backend agent
- JSON schema definition for planner output
- Prompt contract for LLM invocation
- Validation logic with one retry on schema failure
- Planner model definitions
- Service structure and entrypoint
- Unit tests for schema, prompt contract, and output assembly

## Excluded

- Employee assignment
- Data retrieval from external storage or vector database
- Output quality scoring or semantic validation
- Generated plan repair loops beyond one retry
- Frontend integration
- API orchestration changes
- Evaluation or judgment of plan quality

---

# Architecture Rules

## Rule 1 — Single-Purpose Responsibilities

`PlannerAgent` is responsible only for planning structure generation:

- `Generate epics`
- `Generate tasks`
- `Assign priorities`
- `Detect dependencies`
- `Group tasks into sprints`
- `Estimate story points`

All other concerns are outside its responsibility.

---

## Rule 2 — Input Boundary

Planner input is strictly:

- `transcript`: meeting transcript or planning conversation
- `clarification_artifacts`: artifacts produced by clarification engine

No retrieval or additional context may be sourced inside `PlannerAgent`.

---

## Rule 3 — Output Boundary

The output must be a JSON object exactly matching schema requirements. No non-JSON text or markdown may be returned.

If the LLM returns invalid schema, the service may retry once. If the second response is invalid, return a deterministic failure result or raise a controlled schema error.

---

## Rule 4 — No Repair, No Quality Evaluation

PlannerAgent must not:

- assign employees
- perform retrieval
- evaluate plan quality
- validate output beyond schema compliance
- repair or rewrite invalid content except by retrying once

---

# Data Model

## Output Schema

```json
{
  "epics": [
    {
      "id": "string",
      "title": "string",
      "description": "string"
    }
  ],
  "tasks": [
    {
      "id": "string",
      "epic_id": "string",
      "title": "string",
      "description": "string",
      "priority": "low" | "medium" | "high" | "critical",
      "dependencies": ["string"],
      "story_points": number,
      "sprint_id": "string"
    }
  ],
  "sprints": [
    {
      "id": "string",
      "title": "string",
      "goal": "string",
      "start_date": "string",
      "end_date": "string"
    }
  ]
}
```

### Required fields

- `epics`
- `tasks`
- `sprints`

### Additional rules

- `additionalProperties` must be `false`
- `epic_id` in tasks must reference an existing epic
- `sprint_id` in tasks must reference an existing sprint
- `dependencies` may only reference other task `id` values in the same output
- `story_points` must be a positive integer

---

## PlannerAgent Models

Create or extend models in `models/` and `models/api/` as needed.

### `models/sprint_model.py`

Add planner-specific data classes or extend existing sprint structures to represent:

- `EpicPlan`
- `TaskPlan`
- `SprintPlan`
- `PlannerOutput`

### Example dataclasses

```python
@dataclass
class EpicPlan:
    id: str
    title: str
    description: str

@dataclass
class TaskPlan:
    id: str
    epic_id: str
    title: str
    description: str
    priority: str
    dependencies: List[str]
    story_points: int
    sprint_id: str

@dataclass
class SprintPlan:
    id: str
    title: str
    goal: str
    start_date: str
    end_date: str

@dataclass
class PlannerOutput:
    epics: List[EpicPlan]
    tasks: List[TaskPlan]
    sprints: List[SprintPlan]
```

---

# Prompt Contracts

## PlannerAgent prompt

### System instructions

- You are a sprint planning expert.
- Generate a complete sprint plan structure from transcript context and clarification artifacts.
- Never assign employees.
- Never include analysis, explanation, or prose around the JSON output.
- Return JSON only.

### User payload

Provide:

- transcript content
- clarification artifacts summary

### Expected response

Return only a JSON object with `epics`, `tasks`, and `sprints`.

### Example contract

```txt
Input:
- transcript: <full transcript text>
- clarification_artifacts: <clarification artifact JSON>

Output schema:
{
  "epics": [ ... ],
  "tasks": [ ... ],
  "sprints": [ ... ]
}

Rules:
- Use exactly these field names.
- Use `priority` values: low, medium, high, critical.
- Use positive integer `story_points`.
- Use `dependencies` as an array of task IDs only.
- Use `epic_id` and `sprint_id` references from the same output.
- Do not invent employees, names, or assignment details.
- Do not include any fields other than the schema.
```

---

# Validation Logic

## Validation responsibilities

Implement deterministic output validation in the planner service layer.

### Rules

- Validate the JSON parse succeeds
- Validate object shape against the planner schema
- Validate `additionalProperties: false`
- Validate `epic_id` and `sprint_id` references exist
- Validate all `dependencies` reference valid task IDs
- Validate `story_points` are positive integers

## Retry behavior

- First response from the LLM is validated.
- If invalid, retry once with the same prompt and schema contract.
- If the retry also fails, return a controlled error object or raise a schema validation exception through the service boundary.

## Failure behavior

- Do not attempt semantic repair or quality scoring
- Only one retry is allowed
- Record a deterministic validation failure trace in logs

---

# Service Structure

## File layout

```txt
agents/
└── planner_agent.py

services/
└── planner_service.py

models/
└── sprint_model.py
```

## Component responsibilities

- `agents/planner_agent.py`
  - Build prompt payload from transcript and clarification artifacts
  - Call `PlannerService` with the payload
  - Return parsed `PlannerOutput`

- `services/planner_service.py`
  - Invoke `LLMService` with the prompt contract
  - Parse and validate JSON output
  - Retry once if validation fails
  - Return validated planner output or controlled failure

- `models/sprint_model.py`
  - Define `EpicPlan`, `TaskPlan`, `SprintPlan`, and `PlannerOutput`
  - Optionally define helper constructors from raw JSON

---

# Folder Structure

```txt
agents/
├── planner_agent.py

services/
├── planner_service.py

models/
├── sprint_model.py

context/
└── phase-2/
    └── feature-specs/
        └── 05_planner_agent_backend.md
```

---

# Testing Strategy

## Unit tests

Create tests under `tests/` for:

- `tests/test_planner_agent.py`
  - prompt payload assembly
  - no employee assignment in prompt
  - correct input boundary enforcement

- `tests/test_planner_service.py`
  - JSON schema validation success
  - invalid schema failure
  - retry once on invalid output
  - `additionalProperties` rejection
  - invalid references rejection

- `tests/test_sprint_model.py`
  - dataclass construction and serialization
  - reference validation helpers if implemented

## Test cases

- Valid transcript + clarification artifacts produce a complete planner output
- LLM returns valid JSON with required fields
- LLM returns extra fields and is rejected
- LLM returns invalid JSON and triggers retry
- LLM returns valid shape but invalid references and fails
- LLM returns schema-invalid output twice and the service produces deterministic failure

## Contract tests

- Ensure prompt contract text is stable and stored in code constants
- Assert output schema matches the spec
- Test that the retry count is exactly 1 on schema failure

---

# Deliverables

1. Models
   - `models/sprint_model.py`
   - planner output dataclasses

2. Prompt contracts
   - stable prompt instructions inside `agents/planner_agent.py`
   - clear system/user separation

3. Validation logic
   - deterministic JSON schema validation in `services/planner_service.py`
   - one retry when schema invalid

4. Service structure
   - `agents/planner_agent.py`
   - `services/planner_service.py`

5. Folder structure
   - explicit file layout and naming

6. Testing strategy
   - unit tests for prompt assembly, schema validation, retry, and model serialization
