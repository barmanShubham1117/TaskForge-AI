# Feature Spec: Assigner Agent

## Overview

Create a retrieval-driven task assignment agent in `agents/assigner_agent.py` that takes a validated sprint plan, retrieves real employee candidates from the vector database via `tools/retrieval_tools.py`, and uses an LLM to assign each task to the best-matched person. The agent performs batch assignment across all tasks in a single LLM call, never hallucinates names, and returns the sprint plan with `assignee` fields populated.

**Pre-requisite:** Read `AGENTS.md` before starting.

---

## Requirements

### Core Requirements
- Accept a `SprintPlan` (from `models/sprint_model.py`) as input
- Use `tools/retrieval_tools.py` to retrieve real employee candidates — never query the vector DB directly inside the agent
- Use `services/llm_service.py` for LLM-based assignment reasoning
- Assign all tasks across all sprints in a **single batched LLM call** — not one call per task
- Only assign to employees returned by the retrieval tool — never hallucinate or invent names
- Return the sprint plan dict with all `assignee` fields populated
- Log all operations using `logger.py` at appropriate levels
- Handle errors and exceptions efficiently with graceful fallbacks

---

## New File: `tools/retrieval_tools.py`

This file is the **only** interface between agents and the vector database. Agents must not import or call `RetrievalPipeline` or `DBService` directly.

### Class Structure
- **Class**: `RetrievalTools`
- **Singleton Pattern**: Reuse a single `RetrievalPipeline` instance across all calls

### Methods

#### 1. `find_candidates_for_task(task_title: str, task_description: str, tags: List[str], n_results: int = 5) -> List[dict]`
- **Purpose**: Find the most relevant employees for a given task using semantic search
- **Input**:
  - `task_title`: Task title string
  - `task_description`: Task description string
  - `tags`: List of task tags (e.g., `["backend", "python"]`)
  - `n_results`: Max candidates to return (default: 5)
- **Process**:
  - Build a composite query: `"{task_title} {task_description} {' '.join(tags)}"`
  - Call `RetrievalPipeline.retrieve_employees()` with the composite query
  - Return results as-is from the retrieval pipeline
  - Log task title and candidate count
- **Return**: List of employee result dicts (retrieval pipeline result schema)
- **Fallback**: Return `[]` on any failure, log ERROR

#### 2. `find_available_candidates(n_results: int = 10) -> List[dict]`
- **Purpose**: Fetch all employees with `"High"` availability as a fallback candidate pool
- **Input**: `n_results` — max results (default: 10)
- **Process**:
  - Call `RetrievalPipeline.retrieve_employees()` with a broad query and `filters={"availability": "High"}`
  - Return results
  - Log candidate count
- **Return**: List of employee result dicts
- **Fallback**: Return `[]` on failure, log ERROR

#### 3. `format_candidates_for_prompt(candidates: List[dict]) -> str`
- **Purpose**: Format a list of candidate result dicts into a compact, LLM-readable string
- **Input**: List of employee result dicts from the retrieval pipeline
- **Process**:
  - For each candidate, extract `id`, `name`, `role`, `skills`, `experience`, `availability` from `metadata`
  - Format as a numbered list
  - Return the formatted string
- **Return**: Formatted string for inclusion in LLM prompt
- **Example Output**:
  ```
  1. ID: emp_01 | Name: Alice | Role: Backend Developer | Skills: Python, FastAPI | Experience: 4 years | Availability: High
  2. ID: emp_02 | Name: Bob | Role: DevOps Engineer | Skills: Docker, Kubernetes | Experience: 6 years | Availability: Medium
  ```

---

## Assigner Agent (`agents/assigner_agent.py`)

### Class Structure
- **Class**: `AssignerAgent`
- **Pattern**: Follows the same structure as `PlannerAgent` — `__init__`, private helpers, one public entry method

### Methods

#### 1. `__init__(self) -> None`
- Instantiate `LLMService`, `RetrievalTools`
- Set `self.logger = get_logger(__name__)`

#### 2. `assign_sprint_plan(sprint_plan: Dict[str, Any]) -> Dict[str, Any]`
- **Purpose**: Main entry point — takes a sprint plan dict, returns it with all tasks assigned
- **Input**: Sprint plan dict (output of `PlannerAgent.plan_from_transcript()["plan"]`)
- **Process**:
  - Validate and parse input using `validate_sprint_plan()`
  - Collect all tasks across all sprints into a flat list
  - Retrieve candidates for all tasks (see `_retrieve_candidates_for_tasks()`)
  - Build a single batched prompt (see `_build_batch_prompt()`)
  - Call LLM once to get all assignments (see `_call_llm_for_assignments()`)
  - Validate assignments against the retrieved candidate pool — reject any name not in the pool
  - Merge assignments back into the sprint plan dict
  - Log total tasks assigned, elapsed time
- **Return**:
  ```python
  {
    "plan": dict,                    # Sprint plan with assignee fields populated
    "total_elapsed_seconds": float
  }
  ```
- **Fallback**: If LLM call fails, return the plan with all `assignee` fields set to `null` and log ERROR

#### 3. `_retrieve_candidates_for_tasks(tasks: List[Task]) -> Dict[str, List[dict]]`
- **Purpose**: Retrieve employee candidates for every task and return a map of `task_id → candidates`
- **Input**: Flat list of `Task` objects
- **Process**:
  - For each task, call `RetrievalTools.find_candidates_for_task()` using `task.title`, `task.description`, `task.tags`
  - If a task returns no candidates, fall back to `RetrievalTools.find_available_candidates()`
  - Log per-task candidate counts
- **Return**: `Dict[str, List[dict]]` mapping `task.id` to its candidate list

#### 4. `_build_batch_prompt(tasks: List[Task], candidates_map: Dict[str, List[dict]]) -> str`
- **Purpose**: Build a single prompt that asks the LLM to assign all tasks at once
- **Input**: All tasks and their candidate maps
- **Process**:
  - For each task, include: task ID, title, description, story points, priority, tags
  - For each task, include the formatted candidate list using `RetrievalTools.format_candidates_for_prompt()`
  - Instruct the LLM to return a JSON object mapping `task_id → assignee_name`
  - Instruct the LLM to only use names from the provided candidate lists — never invent names
  - Include the assignment output JSON schema in the prompt
- **Return**: Prompt string

**Prompt structure:**
```
You are a sprint task assignment expert. Assign each task below to the best-matching candidate.

Rules:
- You MUST only assign from the provided candidate list for each task.
- Do NOT invent or hallucinate names.
- Return ONLY valid JSON matching the schema below.

Output schema:
{"task_id_1": "Assignee Name", "task_id_2": "Assignee Name", ...}

Tasks and Candidates:

--- Task ID: T-001 ---
Title: Build login API
Description: Implement JWT-based authentication endpoint
Story Points: 5 | Priority: High | Tags: backend, python

Candidates:
1. ID: emp_01 | Name: Alice | Role: Backend Developer | Skills: Python, FastAPI | Experience: 4 years | Availability: High
2. ID: emp_02 | Name: Bob | Role: Full Stack Developer | Skills: Python, React | Experience: 3 years | Availability: Medium

--- Task ID: T-002 ---
...
```

#### 5. `_call_llm_for_assignments(prompt: str) -> Dict[str, str]`
- **Purpose**: Call the LLM with the batch prompt and parse the `task_id → assignee_name` JSON response
- **Input**: Prompt string from `_build_batch_prompt()`
- **Process**:
  - Call `LLMService.generate_sprint_plan()` with the prompt and the assignment output schema
  - Parse and return the JSON response
  - Log LLM call duration
- **Return**: `Dict[str, str]` mapping `task_id → assignee_name`
- **Fallback**: Return `{}` on failure, log ERROR

#### 6. `_validate_and_merge_assignments(sprint_plan: SprintPlan, assignments: Dict[str, str], candidates_map: Dict[str, List[dict]]) -> Dict[str, Any]`
- **Purpose**: Validate LLM assignments against the retrieved candidate pool and merge into the plan
- **Input**: Parsed sprint plan, LLM assignment map, candidates map
- **Process**:
  - For each task, check if the assigned name exists in the task's candidate list metadata
  - If the name is not found in the candidate pool → set `assignee = null`, log WARNING
  - If the name is valid → set `assignee = name`
  - Return the updated sprint plan as a dict
- **Return**: Sprint plan dict with `assignee` fields populated or `null`

---

## LLM Assignment Output Schema

The LLM must return a flat JSON object mapping task IDs to assignee names:

```json
{
  "T-001": "Alice",
  "T-002": "Bob",
  "T-003": "Alice"
}
```

This schema is passed to `LLMService.generate_sprint_plan()` as the `schema` argument to enforce structured output.

```python
ASSIGNMENT_OUTPUT_SCHEMA = {
    "type": "object",
    "additionalProperties": {"type": "string"}
}
```

---

## Error Handling & Fallback Strategy

### Input Validation Errors
- Invalid or empty sprint plan → Log ERROR, raise `ValueError`
- Sprint plan with no tasks → Log WARNING, return plan unchanged

### Retrieval Failures
- `find_candidates_for_task()` returns `[]` → Fall back to `find_available_candidates()`
- Both return `[]` → Log WARNING, skip task assignment (leave `assignee = null`)

### LLM Failures
- LLM call fails or returns invalid JSON → Log ERROR, return plan with all `assignee = null`
- LLM assigns a name not in the candidate pool → Log WARNING, set `assignee = null` for that task

### Logging Strategy
- **INFO**: Assignment started, total tasks, LLM call initiated, assignment completed with counts
- **WARNING**: Task with no candidates, LLM assigned unknown name, partial assignment
- **ERROR**: LLM failure, retrieval failure, validation failure

---

## Integration Points

1. **Retrieval Tools** (`tools/retrieval_tools.py`):
   - Only interface for employee retrieval — agent never touches `RetrievalPipeline` directly
   - Provides formatted candidate strings for prompt construction

2. **LLM Service** (`services/llm_service.py`):
   - Single batched call for all task assignments
   - Reuse `generate_sprint_plan()` with the assignment schema

3. **Sprint Model** (`models/sprint_model.py`):
   - Use `validate_sprint_plan()` to parse and validate input
   - Use `SprintPlan.to_dict()` to serialize the output

4. **Planner Agent** (`agents/planner_agent.py`):
   - Output of `PlannerAgent.plan_from_transcript()["plan"]` is the direct input to `AssignerAgent.assign_sprint_plan()`

5. **API Layer** (`app/main.py`):
   - Expose an endpoint that chains `PlannerAgent` → `AssignerAgent`
   - Pass the plan dict from planner output directly to assigner input

---

## Example Usage

### Chained Agent Pattern (API)

```python
from agents.planner_agent import PlannerAgent
from agents.assigner_agent import AssignerAgent

planner = PlannerAgent()
assigner = AssignerAgent()

# Step 1: Generate sprint plan from transcript
plan_output = planner.plan_from_transcript(transcript)

# Step 2: Assign tasks using retrieved employee context
assigned_output = assigner.assign_sprint_plan(plan_output["plan"])

print(assigned_output["plan"])
print(f"Completed in {assigned_output['total_elapsed_seconds']}s")
```

### Direct Usage

```python
from agents.assigner_agent import AssignerAgent

assigner = AssignerAgent()

sprint_plan = {
    "sprints": [
        {
            "sprint_name": "Sprint 1",
            "sprint_number": 1,
            "tasks": [
                {
                    "id": "T-001",
                    "title": "Build login API",
                    "description": "JWT-based auth endpoint",
                    "story_points": 5,
                    "priority": "High",
                    "status": "To Do",
                    "assignee": None,
                    "dependencies": [],
                    "tags": ["backend", "python"]
                }
            ],
            ...
        }
    ],
    "notes": ""
}

result = assigner.assign_sprint_plan(sprint_plan)
# result["plan"]["sprints"][0]["tasks"][0]["assignee"] → "Alice"
```

---

## Testing Considerations

- **Assignment Tests**:
  - All tasks in a valid sprint plan receive an assignee from the candidate pool
  - Tasks with no matching candidates have `assignee = null`
  - LLM-hallucinated names are rejected and set to `null`

- **Retrieval Tool Tests**:
  - `find_candidates_for_task()` returns ranked results for a given task
  - `find_available_candidates()` returns only `"High"` availability employees
  - `format_candidates_for_prompt()` produces correct formatted string

- **Batch Prompt Tests**:
  - Prompt includes all tasks and their respective candidate lists
  - Prompt schema enforces JSON-only output

- **Error Scenario Tests**:
  - LLM failure returns plan with all `assignee = null`
  - Empty retrieval falls back to available candidates pool
  - Invalid sprint plan input raises `ValueError`

- **Logging**:
  - INFO logged at start and completion with task counts
  - WARNING logged for each unresolvable task assignment
  - ERROR logged for LLM and retrieval failures

---

## Performance Notes

- Single LLM call for all tasks: avoids N×LLM latency for large sprint plans
- Retrieval per task: ~50-100ms each; for 10 tasks ~0.5-1s total
- Estimated end-to-end for a 10-task sprint plan: ~3-6 seconds
- Candidate pool per task: keep `n_results=5` to limit prompt size

---

## Future Extensions

- Workload balancing: track assignments within a session to avoid overloading one person
- Confidence scoring: include LLM reasoning per assignment alongside the name
- Re-assignment endpoint: re-run assignment for a single task without re-processing the full plan
- Multi-sprint awareness: consider assignments across sprints to distribute load evenly
