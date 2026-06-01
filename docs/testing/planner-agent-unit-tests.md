# Planner Agent Unit Tests

This test suite covers the Phase 2 Planner Agent backend artifacts without
integrating them with API endpoints, workspace orchestration, retrieval,
assignment, evaluation, validation repair, or frontend flows.

## Test Files

- `tests/planner/test_sprint_model.py`
- `tests/planner/test_planner_service.py`
- `tests/planner/test_planner_agent.py`

## Covered Scenarios

- `PlannerOutput` serializes to the Phase 2 planner contract shape
- `PlannerOutput` constructs from raw JSON payloads
- `PlannerService` accepts valid planner JSON
- `PlannerService` rejects unsupported extra fields
- `PlannerService` rejects invalid `epic_id` references
- `PlannerService` rejects invalid dependency references
- `PlannerService` rejects non-positive `story_points`
- `PlannerService` retries exactly once after invalid JSON
- `PlannerService` retries exactly once when the LLM service raises a JSON
  parse error
- `PlannerService` raises a deterministic schema error after retry failure
- `PlannerAgent` assembles prompts from transcript and clarification artifacts
- `PlannerAgent` legacy `plan_from_transcript` wrapper returns the nested sprint
  shape expected by existing API and assignment flows
- `PlannerAgent` prompt contract prohibits employee assignment and retrieval
- `PlannerAgent` rejects empty transcripts before calling the service
- planner output can be converted to the legacy nested sprint plan shape

## Validation Boundary

The planner service validates only schema and reference integrity:

- root fields: `epics`, `tasks`, `sprints`
- no additional properties
- allowed priority values: `low`, `medium`, `high`, `critical`
- positive integer `story_points`
- task `epic_id` references an existing epic
- task `sprint_id` references an existing sprint
- dependencies reference task IDs from the same planner output

The tests intentionally do not validate plan quality, workload balance,
assignment suitability, retrieval relevance, warning generation, or repair
behavior. Those responsibilities belong to later Phase 2 workflow units.

## LLM Isolation

Tests do not call Groq, Ollama, or any external service. Planner service tests
inject a fake LLM service, and planner agent tests inject a fake planner
service. This keeps the suite deterministic and local.

## Run Commands

Install test dependencies:

```bash
python -m pip install -r requirements-dev.txt
```

Run the planner test package:

```bash
python -m pytest tests/planner
```

Run planner and clarification backend tests together:

```bash
python -m pytest tests/planner tests/clarification
```

Run the full backend test suite:

```bash
python -m pytest
```
