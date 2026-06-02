# Feature Specification
# TaskForge AI — Phase 2
# Task 11: Planner Pipeline Orchestrator

Version: 1.0
Priority: Critical
Dependencies: Task 4 (Clarification Engine), Task 5 (Planner Agent), Task 6 (Retriever Layer), Task 7 (Assigner Agent), Task 8 (Evaluation Layer), Task 9 (Validation Layer), Task 10 (Workspace Persistence)
Owner: AI Agent

---

# Implementation Boundary

This task wires all existing Phase 2 backend modules into a single deterministic planning pipeline and exposes it through two API endpoints.

The scope is limited to:
- Implementing `PlannerPipelineOrchestrator` in `app/orchestration/`
- Registering `POST /generate-plan` and `GET /workspace/{id}` in `app/api/`
- Adapting `PlannerOutput` and `AssignmentBatchResult` into `WorkspaceStateSchema` for persistence
- Writing unit tests for orchestration sequencing and error handling
- After the complete Phase 2 pipeline is implemented and verified, safely removing legacy Phase 1 routes and dead compatibility code that are no longer used by the Phase 2 workflow

Do not implement:
- Repair workflows
- Conversational editing
- Streaming
- Export
- Any new agents or workflow engines
- Any business logic not already defined in the six upstream modules

---

# Objective

Build a stateless orchestrator that sequences the six already-implemented modules in the correct order, validates inter-stage outputs, assembles `WorkspaceStateSchema`, persists it, and returns it to the caller.

The orchestrator is a coordinator only. Every planning decision belongs to the module that makes it.

---

# Success Criteria

- `POST /generate-plan` accepts a transcript and returns a fully populated `WorkspaceStateSchema`
- `GET /workspace/{id}` returns a previously persisted `WorkspaceStateSchema` by ID
- The orchestrator calls each module in the correct sequence and passes the correct inputs
- A module failure at any stage results in a controlled error response, not an unhandled exception
- Stage outputs are validated at defined checkpoints before the next stage proceeds
- `ReasoningEvent` entries are collected throughout the pipeline and included in the final workspace
- `WorkspaceStateSchema` is persisted before the response is returned
- All six upstream module test suites remain unaffected
- Proper logging using `utils/logger.py`

---

# Scope

## Included

- `PlannerPipelineOrchestrator` in `app/orchestration/planner_pipeline.py`
- API route handlers in `app/api/plan.py`
- `WorkspaceAssembler` adapter in `app/orchestration/workspace_assembler.py`
- Unit tests in `tests/orchestration/`
- Registration of the two routes in `app/main.py`

## Excluded

- Repair logic
- Conversational editing or operations endpoints
- Streaming (SSE/WebSocket)
- Export workflows
- New agents, LLM calls, or scoring logic
- Modifications to any upstream module
- Frontend changes
- `POST /operations` endpoint (future task)
- `POST /export/trello` endpoint (future task)
- Legacy Phase 1 cleanup before the Phase 2 pipeline acceptance criteria pass

---

# Architecture Rules

## Rule 1 — Coordination Only

`PlannerPipelineOrchestrator` must not contain:
- Sprint generation logic
- Assignment selection logic
- Scoring formulas
- Validation rules
- Storage implementation details

It calls module entry points and passes results forward. Nothing more.

## Rule 2 — Module Boundaries

The orchestrator uses only the public interfaces of each module:

| Module | Public Entry Point |
|---|---|
| Clarification Engine | `run_clarification(transcript)` from `agents/clarification/__init__.py` |
| Planner Agent | `PlannerAgent.generate_plan(transcript, clarification_artifact)` from `agents/planner_agent.py` |
| Retriever Layer | `TaskRetrieverPipeline.retrieve_for_tasks(tasks)` from `rag/retrieval/retrieval_pipeline.py` |
| Assigner Agent | `AssignerAgent.assign_batch(retrieval_results)` from `agents/assigner_agent.py` |
| Evaluation Layer | `EvaluationService.evaluate(inputs)` from `services/evaluation/evaluation_service.py` |
| Validation Layer | `ValidationEngine.validate(inputs)` from `services/validation/validation_engine.py` |
| Workspace Storage | `WorkspaceStorageService.save_workspace(schema)` from `services/workspace/storage_service.py` |
| Workspace Retrieval | `WorkspaceRetrievalService.get_workspace(id)` from `services/workspace/retrieval_service.py` |

The orchestrator must not import from internal submodules of any upstream module (e.g., `agents/assigner/candidate_evaluator.py`).

## Rule 3 — Single Workspace ID Per Run

Each call to `POST /generate-plan` generates exactly one `workspace_id` using `uuid4`. The same ID is used throughout the pipeline and returned in the response.

## Rule 4 — No State Mutation After Persistence

`WorkspaceStateSchema` is assembled once at the end of the pipeline and persisted. The orchestrator does not mutate workspace state after the `save_workspace` call.

## Rule 5 — Input Preparation Is Orchestrator Responsibility

The orchestrator is responsible for constructing the structured inputs expected by the Evaluation Layer and Validation Layer from upstream outputs. These inputs are defined by the specs of those modules and require no new business logic — only data mapping from one module's output to the next module's input.

---

# Pipeline Sequence

```
POST /generate-plan
  │
  ├── 1. Generate workspace_id
  │
  ├── 2. Clarification Engine
  │       run_clarification(transcript)
  │       → ClarificationArtifact
  │       [checkpoint: artifact is always returned; never blocks]
  │
  ├── 3. Planner Agent
  │       PlannerAgent.generate_plan(transcript, clarification_artifact)
  │       → PlannerOutput (epics, tasks, sprints)
  │       [checkpoint: validate PlannerOutput has non-empty tasks and sprints]
  │
  ├── 4. Retriever Layer
  │       TaskRetrieverPipeline.retrieve_for_tasks(tasks)
  │       → RetrievalBatchResult
  │       [checkpoint: validate successful_retrievals > 0 or tasks list is empty]
  │
  ├── 5. Assigner Agent
  │       AssignerAgent.assign_batch(retrieval_results)
  │       → AssignmentBatchResult
  │       [checkpoint: validate assignments list length matches tasks list length]
  │
  ├── 6. Evaluation Layer
  │       EvaluationService.evaluate(EvaluationInput)
  │       → EvaluationResult
  │       [checkpoint: result is always returned; scorer fallbacks handle failures]
  │
  ├── 7. Validation Layer
  │       ValidationEngine.validate(ValidationInput)
  │       → ValidationResult
  │       [checkpoint: result is always returned; rule fallbacks handle failures]
  │
  ├── 8. Assemble WorkspaceStateSchema
  │       WorkspaceAssembler.assemble(...)
  │       → WorkspaceStateSchema
  │
  ├── 9. Persist
  │       WorkspaceStorageService.save_workspace(schema)
  │
  └── 10. Return response
          { "workspace": WorkspaceStateSchema }
```

---

# Validation Checkpoints

Checkpoints are evaluated between stages. A checkpoint failure raises `PipelineStageError`, which is caught at the orchestrator boundary and returned as a structured error response.

## Checkpoint 1 — After Clarification

```
Always passes. ClarificationArtifact is always produced.
No blocking condition.
```

## Checkpoint 2 — After Planner

```
Fail if PlannerOutput is None
Fail if PlannerOutput.tasks is empty
Fail if PlannerOutput.sprints is empty
```

Error: `PLANNER_OUTPUT_EMPTY`

## Checkpoint 3 — After Retrieval

```
Fail if RetrievalBatchResult is None
Fail if RetrievalBatchResult.total_tasks > 0
    AND RetrievalBatchResult.successful_retrievals == 0
```

Error: `RETRIEVAL_TOTAL_FAILURE`

Note: Partial failures (some tasks retrieved, some not) are acceptable. The assigner handles unassigned candidates via its own fallback.

## Checkpoint 4 — After Assignment

```
Fail if AssignmentBatchResult is None
Fail if len(AssignmentBatchResult.assignments) != len(tasks)
```

Error: `ASSIGNMENT_COUNT_MISMATCH`

Note: Tasks assigned to `"UNASSIGNED"` are valid outcomes. The checkpoint verifies structural completeness only.

## Checkpoint 5 — After Evaluation

```
Always passes. EvaluationService uses fail-safe fallbacks per scorer.
No blocking condition.
```

## Checkpoint 6 — After Validation

```
Always passes. ValidationEngine uses fail-safe fallbacks per rule.
No blocking condition.
```

---

# Reasoning Event Collection

The orchestrator collects a `ReasoningEvent` after each stage and includes them in the assembled `WorkspaceStateSchema`.

```python
@dataclass
class ReasoningEvent:
    timestamp: str       # ISO 8601 UTC
    event_type: str      # ANALYSIS | PLANNING | RETRIEVAL | ASSIGNMENT | EVALUATION | VALIDATION
    title: str
    summary: str
```

Events to emit:

| Stage | event_type | title | summary |
|---|---|---|---|
| After Clarification | `ANALYSIS` | `"Transcript Analysis"` | `"Clarification complete. {n} gap(s) detected."` |
| After Planner | `PLANNING` | `"Sprint Plan Generated"` | `"Generated {n} sprints with {m} tasks."` |
| After Retrieval | `RETRIEVAL` | `"Employee Candidates Retrieved"` | `"Retrieved candidates for {n}/{m} tasks."` |
| After Assignment | `ASSIGNMENT` | `"Tasks Assigned"` | `"Assigned {n} tasks. {m} unassigned."` |
| After Evaluation | `EVALUATION` | `"Plan Evaluated"` | `"Assignment confidence: {score:.0%}. Sprint balance: {balance}/100."` |
| After Validation | `VALIDATION` | `"Validation Complete"` | `"{n} warning(s) detected."` |

Reasoning events must not include raw scores, internal IDs, LLM outputs, or chain-of-thought content. Summaries are human-readable status messages only.

---

# Input Preparation

The orchestrator prepares structured inputs for the Evaluation Layer and Validation Layer from upstream outputs. No scoring logic is introduced here — only data mapping.

## EvaluationInput Construction

```python
EvaluationInput(
    sprint_plan=sprint_plan,                           # from WorkspaceAssembler
    retrieval_results=retrieval_batch.results,         # from TaskRetrieverPipeline
    assignment_results=assignment_batch,               # from AssignerAgent
    employee_story_points=_compute_employee_points(sprint_plan, assignment_batch),
    task_skills=_extract_task_skills(planner_output),
    employee_skills=_extract_employee_skills(retrieval_batch),
)
```

Three helper methods on the orchestrator (or assembler) handle the mapping:

- `_compute_employee_points(sprint_plan, assignment_batch) -> Dict[str, int]`
  Sums `task.story_points` per `employee_id` from assignments.

- `_extract_task_skills(planner_output) -> Dict[str, List[str]]`
  Tokenizes `task.title + " " + task.description` per task into skill terms.
  Uses the same tokenization logic as `TaskQueryBuilder.extract_skill_terms`.

- `_extract_employee_skills(retrieval_batch) -> Dict[str, List[str]]`
  Collects `candidate.skills` per `employee_id` from retrieval candidates.

These are pure mapping functions with no external calls.

## ValidationInput Construction

```python
ValidationInput(
    sprint_plan=sprint_plan,
    evaluation=evaluation_summary,        # EvaluationSummary from workspace evaluation field
    per_task_confidence=per_task_scores,  # from EvaluationResult.assignment_confidence.per_task_scores
)
```

`EvaluationSummary` is populated from the five `EvaluationResult` sub-results before constructing `ValidationInput`.

---

# WorkspaceAssembler

File: `app/orchestration/workspace_assembler.py`

Responsibility: Convert all pipeline outputs into a `WorkspaceStateSchema` ready for persistence.

The assembler handles the structural mapping between the planning layer's dataclass objects and the persistence layer's Pydantic schemas. No business logic. No scoring. Pure data transformation.

## Interface

```python
class WorkspaceAssembler:
    def assemble(
        self,
        workspace_id: str,
        transcript: str,
        clarification_artifact: ClarificationArtifact,
        planner_output: PlannerOutput,
        assignment_batch: AssignmentBatchResult,
        evaluation_result: EvaluationResult,
        validation_result: ValidationResult,
        reasoning_events: List[ReasoningEvent],
    ) -> WorkspaceStateSchema: ...
```

## Mapping Responsibilities

- `workspace_id` → `WorkspaceStateSchema.workspace_id` and `metadata.workspace_id`
- `transcript` → `WorkspaceStateSchema.transcript` as `{"text": transcript}`
- `clarification_artifact` → `metadata.clarification` (written to `WorkspaceMetadataSchema` as a dict)
- `planner_output` (epics + tasks + sprints) → `SprintPlanSchema` with tasks mapped to `TaskSchema`
- `assignment_batch.assignments` → `AssignmentSchema` list and task-level `assignee` + `reasoning_summary` + `confidence_score` fields on each `TaskSchema`
- `evaluation_result` → `EvaluationSummarySchema`
- `validation_result.warnings` → `List[WarningSchema]`
- `reasoning_events` → `List[ReasoningEventSchema]`
- `status.phase` → `"complete"`
- `status.last_updated` → ISO 8601 UTC timestamp at assembly time
- `metadata.created_at` → ISO 8601 UTC timestamp at assembly time

The assembler must never call LLMs, query storage, or perform scoring.

---

# Folder Structure

```
app/
├── api/
│   ├── __init__.py
│   └── plan.py                          # Route handlers for /generate-plan and /workspace/{id}
├── orchestration/
│   ├── __init__.py
│   ├── planner_pipeline.py              # PlannerPipelineOrchestrator
│   └── workspace_assembler.py           # WorkspaceAssembler
├── __init__.py
├── config.py                            # existing — unchanged
└── main.py                              # register new routes

tests/
└── orchestration/
    ├── __init__.py
    ├── conftest.py
    ├── test_planner_pipeline.py
    └── test_workspace_assembler.py
```

---

# PlannerPipelineOrchestrator

File: `app/orchestration/planner_pipeline.py`

```python
class PlannerPipelineOrchestrator:
    def __init__(
        self,
        llm_service: LLMService,
        storage_service: WorkspaceStorageService,
    ) -> None: ...

    def run(self, transcript: str) -> WorkspaceStateSchema: ...
```

## Constructor

The orchestrator receives `LLMService` and `WorkspaceStorageService` via constructor injection. It instantiates all other module dependencies internally:

- `TaskRetrieverPipeline()`
- `AssignerAgent(llm_service)`
- `EvaluationService()`
- `ValidationEngine()`
- `WorkspaceAssembler()`

`PlannerAgent` and `run_clarification` are imported directly (they manage their own LLM dependency via `LLMService` internally or accept it as a parameter per their existing interface).

## Run Method

The `run` method executes the full pipeline sequence, collects reasoning events, validates checkpoints, assembles the workspace schema, persists it, and returns it.

On any `PipelineStageError`, it raises the error to the route handler for conversion to an HTTP error response. It does not swallow stage errors silently.

---

# Error Handling

## Error Types

```python
class PipelineError(Exception):
    """Base exception for orchestration pipeline errors."""

class PipelineStageError(PipelineError):
    """Raised when a stage output fails a validation checkpoint."""
    def __init__(self, stage: str, code: str, detail: str) -> None: ...
```

Define in `app/orchestration/planner_pipeline.py`.

## Error Codes

| Code | Stage | Cause |
|---|---|---|
| `PLANNER_OUTPUT_EMPTY` | Planner | No tasks or sprints returned |
| `RETRIEVAL_TOTAL_FAILURE` | Retrieval | All retrievals failed |
| `ASSIGNMENT_COUNT_MISMATCH` | Assignment | Assignment count does not match task count |
| `PIPELINE_UNEXPECTED_ERROR` | Any | Uncaught exception from a module |

## Route Handler Behavior

The route handler catches `PipelineStageError` and `PipelineError` and returns:

```json
{
  "error": "PipelineStageError",
  "message": "<detail>",
  "code": "<code>"
}
```

with HTTP status `422`.

Any unexpected exception returns HTTP status `500` with `"code": "PIPELINE_UNEXPECTED_ERROR"`.

---

# API Route Handlers

File: `app/api/plan.py`

## POST /generate-plan

```python
@router.post("/generate-plan")
async def generate_plan(request: GeneratePlanRequest) -> GeneratePlanResponse:
    ...
```

- Instantiates dependencies and calls `PlannerPipelineOrchestrator.run(transcript)`
- Returns `GeneratePlanResponse(workspace=schema)`
- Catches `PipelineError` and returns structured error response

## GET /workspace/{id}

```python
@router.get("/workspace/{workspace_id}")
async def get_workspace(workspace_id: str) -> GetWorkspaceResponse:
    ...
```

- Calls `WorkspaceRetrievalService.get_workspace(workspace_id)`
- Returns `GetWorkspaceResponse(workspace=schema)` if found
- Returns HTTP 404 if `get_workspace` returns `None`

## Request and Response Models

Use existing models from `models/api/api_models.py`. If `GeneratePlanRequest` and `GeneratePlanResponse` are not yet defined there, add them in this task — they are trivial wrappers:

```python
class GeneratePlanRequest(BaseModel):
    transcript: str

class GeneratePlanResponse(BaseModel):
    workspace: WorkspaceStateSchema

class GetWorkspaceResponse(BaseModel):
    workspace: WorkspaceStateSchema
```

---

# Route Registration

In `app/main.py`, include the new router:

```python
from app.api.plan import router as plan_router
app.include_router(plan_router, prefix="/api")
```

Preserve all existing routes.

---

# Post-Pipeline Legacy Cleanup

After the Phase 2 planner pipeline is implemented, persisted, exposed through API routes, and verified by the orchestration and upstream test suites, perform a separate cleanup pass for obsolete Phase 1 code.

This cleanup must be safe and evidence-driven. Remove only routes, files, methods, imports, and tests that are no longer used by the Phase 2 workflow and are not required by active API contracts.

## Cleanup Targets

Review and remove only if unused:

- Legacy Phase 1 planning route `POST /api/plan-sprint`
- Legacy planner compatibility code such as `plan_from_transcript`
- Legacy assigner compatibility code such as `assign_sprint_plan`
- Legacy sprint planning request/response models that only support Phase 1 routes
- Imports and helper code that exist only for removed Phase 1 endpoints
- Tests that validate removed Phase 1 behavior only

Do not remove:

- Employee ingestion, retrieval, or management routes still required by Phase 2 retrieval
- Trello export code unless a Phase 2 export replacement exists and is verified
- Shared models or services that are still imported by Phase 2 modules
- Any compatibility code still referenced by tests, API contracts, or frontend services

## Cleanup Safety Rules

- Complete and verify the Phase 2 pipeline before deleting any legacy code
- Use repository search to prove each removal is unreferenced
- Keep cleanup separate from core pipeline implementation where practical
- Run the full backend test suite after cleanup
- Update `progress-tracker.md` with removed legacy surfaces and verification results
- Do not change Phase 2 route behavior during cleanup

## Cleanup Acceptance Criteria

1. `POST /api/generate-plan` still returns a persisted `WorkspaceStateSchema`
2. `GET /api/workspace/{id}` still retrieves persisted workspaces
3. All Phase 2 orchestration tests still pass
4. All retained backend tests still pass
5. No active Phase 2 module imports removed legacy code
6. API documentation and progress tracking no longer reference removed Phase 1 routes as active workflows

---

# Testing Strategy

All tests use `unittest.mock.patch` or constructor-injected mocks. No real LLM calls, no real file I/O, no real Chroma queries.

## `tests/orchestration/conftest.py`

Shared fixtures:

- `mock_clarification_artifact` — `ClarificationArtifact` with `has_gaps=False`
- `mock_planner_output` — `PlannerOutput` with 2 sprints and 4 tasks
- `mock_retrieval_batch` — `RetrievalBatchResult` with candidates for all tasks
- `mock_assignment_batch` — `AssignmentBatchResult` with all tasks assigned
- `mock_evaluation_result` — `EvaluationResult` with neutral scores
- `mock_validation_result` — `ValidationResult` with no warnings
- `mock_workspace_schema` — assembled `WorkspaceStateSchema`
- `mock_llm_service` — `MagicMock` of `LLMService`
- `mock_storage_service` — `MagicMock` of `WorkspaceStorageService`

## `tests/orchestration/test_planner_pipeline.py`

```python
def test_run_calls_modules_in_correct_sequence()
def test_run_returns_workspace_state_schema()
def test_run_persists_workspace_before_returning()
def test_run_raises_pipeline_stage_error_on_empty_planner_output()
def test_run_raises_pipeline_stage_error_on_total_retrieval_failure()
def test_run_raises_pipeline_stage_error_on_assignment_count_mismatch()
def test_run_collects_six_reasoning_events()
def test_run_workspace_id_is_consistent_throughout()
def test_clarification_failure_does_not_block_pipeline()
def test_evaluation_failure_uses_fallback_and_continues()
def test_validation_failure_uses_fallback_and_continues()
def test_module_unexpected_exception_raises_pipeline_error()
```

## `tests/orchestration/test_workspace_assembler.py`

```python
def test_assemble_sets_workspace_id()
def test_assemble_maps_planner_output_to_sprint_plan_schema()
def test_assemble_maps_assignments_to_task_assignees()
def test_assemble_maps_evaluation_to_evaluation_summary_schema()
def test_assemble_maps_validation_warnings()
def test_assemble_maps_reasoning_events()
def test_assemble_sets_status_phase_to_complete()
def test_assemble_sets_last_updated_timestamp()
def test_assemble_transcript_stored_as_dict()
```

---

# Logging Standards

Use `utils/logger.py` throughout.

```python
logger.info("Pipeline started — workspace_id=%s", workspace_id)
logger.info("Stage complete — stage=%s workspace_id=%s", stage_name, workspace_id)
logger.warning("Checkpoint warning — stage=%s code=%s", stage_name, code)
logger.error("Stage failed — stage=%s error=%s", stage_name, error)
logger.info("Workspace persisted — workspace_id=%s", workspace_id)
logger.info("Pipeline complete — workspace_id=%s", workspace_id)
```

Do not log transcript content, LLM responses, or workspace plan details. Log IDs, stage names, and outcome summaries only.

---

# Dependency Injection

The orchestrator receives `LLMService` and `WorkspaceStorageService` from the route handler. Route handlers instantiate dependencies at request time using module-level singletons or FastAPI dependency injection (`Depends`).

This keeps the orchestrator testable — tests inject mock services directly.

---

# Integration with Existing API

The Phase 2 planning routes are exposed through `/api/generate-plan` and `/api/workspace/{workspace_id}`. After the Phase 2 pipeline is implemented and verified, the obsolete Phase 1 planning route `/api/plan-sprint` and its compatibility code are removed.

Employee ingestion and management routes remain available because Phase 2 retrieval still depends on employee data. Trello export remains available as the existing optional export surface until the dedicated Phase 2 export workflow replaces it.

The Phase 2 orchestrator uses only the Phase 2 planner and assigner interfaces (`generate_plan`, `assign_batch`).

---

# Implementation Checklist

- [ ] Create `app/api/__init__.py`
- [ ] Create `app/api/plan.py` with `POST /generate-plan` and `GET /workspace/{id}` handlers
- [ ] Create `app/orchestration/__init__.py`
- [ ] Create `app/orchestration/planner_pipeline.py` with `PlannerPipelineOrchestrator` and error types
- [ ] Create `app/orchestration/workspace_assembler.py` with `WorkspaceAssembler`
- [ ] Add `GeneratePlanRequest`, `GeneratePlanResponse`, `GetWorkspaceResponse` to `models/api/api_models.py`
- [ ] Register new routes in `app/main.py`
- [ ] Create `tests/orchestration/__init__.py`
- [ ] Create `tests/orchestration/conftest.py` with all shared fixtures
- [ ] Write `tests/orchestration/test_planner_pipeline.py`
- [ ] Write `tests/orchestration/test_workspace_assembler.py`
- [ ] Confirm zero new business logic exists in orchestration layer
- [ ] Confirm all six upstream test suites still pass
- [ ] After pipeline verification, audit legacy Phase 1 route/code references
- [ ] Remove only unused Phase 1 route and compatibility code that is not required by Phase 2
- [ ] Confirm Phase 2 API behavior and retained backend tests still pass after cleanup

---

# Future Extensions (Out of Scope)

- Streaming reasoning events via SSE during pipeline execution
- Repair pipeline triggered by validation `has_critical=True`
- `POST /operations` conversational editing endpoint
- Workspace listing and search endpoints
- Pipeline execution time tracking and telemetry
- Background task execution via FastAPI `BackgroundTasks`

---

# Acceptance Criteria

1. `POST /generate-plan` returns a fully populated `WorkspaceStateSchema` for a valid transcript
2. `GET /workspace/{id}` returns the persisted workspace for a known ID
3. `GET /workspace/{id}` returns HTTP 404 for an unknown ID
4. The pipeline executes all six modules in the specified sequence
5. Each module receives only its documented inputs — no cross-module data leakage
6. A planner failure (empty output) returns HTTP 422 with `PLANNER_OUTPUT_EMPTY`
7. `WorkspaceStateSchema` is persisted before the response is returned to the caller
8. Six `ReasoningEvent` entries are present in the returned workspace
9. All orchestration unit tests pass with mocked dependencies
10. All six upstream test suites pass without modification
11. Logging captures pipeline start, each stage outcome, persistence, and completion
12. No LLM calls, scoring logic, or validation rules exist in the orchestration layer
13. After the pipeline is complete, obsolete Phase 1 route/code cleanup is performed safely without impacting the Phase 2 workflow
