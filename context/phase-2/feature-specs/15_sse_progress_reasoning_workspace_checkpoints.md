# Feature Specification
# TaskForge AI - Phase 2
# Task 15: SSE, Progress Events, Reasoning Events, Workspace Updates, and Pipeline Checkpoints

Version: 1.0
Priority: High
Dependencies: Task 1 (Architecture Foundation), Task 11 (Planner Pipeline Orchestrator), Task 12 (SQLite Workspace Persistence), Task 13 (Workspace Persistence Integration), Task 14 (Assignment LLM Call Reduction)
Owner: AI Agent

---

# Status

- Status: Implemented
- Date: 2026-06-04
- Scope: Backend streaming workflow only
- Primary goal: Expose observable pipeline progress through backend SSE without making streamed events authoritative state

---

# Objective

Implement a Server-Sent Events workflow for the existing Phase 2 planning pipeline.

The implementation should stream:
- SSE lifecycle events
- Progress events
- Reasoning events
- Workspace update events
- Pipeline checkpoint events

The streaming layer must improve perceived intelligence and transparency while preserving the current invariant:

```txt
WorkspaceState remains the single source of truth.
SSE events are informational and reconstructable.
```

---

# Problem Statement

The current planning API returns the final workspace only after the full pipeline completes.

This hides meaningful work that already occurs inside the orchestrator:
- clarification
- planning
- retrieval
- assignment
- evaluation
- validation
- assembly
- persistence

The system already creates final reasoning events and checkpoint errors, but API consumers cannot observe pipeline progress while the request is running.

TaskForge AI Phase 2 needs a controlled streaming layer so users can see planning progression, summarized reasoning, checkpoint outcomes, and final workspace availability without exposing raw chain-of-thought or adding WebSocket-level complexity.

---

# Non-Negotiable Constraints

1. Use SSE as the first Phase 2 streaming transport.
2. Do not implement WebSockets in this task.
3. Do not expose raw chain-of-thought, hidden prompts, internal deliberation, or raw LLM outputs.
4. Do not make streamed events the source of truth.
5. Do not persist partial workspace state unless a later task explicitly defines resumable background planning.
6. Do not perform frontend changes in this task.
7. Do not add autonomous repair, recursive planning, or background agent behavior.
8. Do not change the existing non-streaming `POST /api/generate-plan` response shape.
9. Do not require Redis, Celery, Kafka, queues, or paid infrastructure.
10. Streaming failures must degrade safely to the existing request-response workflow.

---

# Desired Runtime Flow

Add a streaming route parallel to the existing generate-plan route:

```txt
POST /api/generate-plan/stream
  -> returns text/event-stream
  -> runs PlannerPipelineOrchestrator in streaming mode
  -> emits progress, reasoning, checkpoint, and workspace update events
  -> emits final completion or failure event
```

The existing route remains:

```txt
POST /api/generate-plan
  -> returns final GeneratePlanResponse
```

Both routes must use the same orchestration logic and produce equivalent final workspace state.

---

# Event Categories

## 1. SSE Implementation

SSE provides a lightweight one-way event stream from FastAPI to API consumers.

Required backend behavior:

```txt
Content-Type: text/event-stream
Cache-Control: no-cache
Connection: keep-alive
```

Each emitted event must follow the SSE format:

```txt
event: <event_name>
data: <json_payload>

```

The stream must emit JSON payloads only. Do not send plain text payloads.

## 2. Progress Events

Progress events communicate workflow stage movement.

Examples:

```txt
workflow.started
stage.started
stage.completed
workflow.completed
workflow.failed
```

Progress is approximate and user-facing. It must not imply exact runtime guarantees.

## 3. Reasoning Events

Reasoning events expose summarized AI workflow visibility.

Examples:

```txt
reasoning.generated
reasoning.updated
```

Reasoning event payloads should mirror the existing `ReasoningEventSchema` shape:

```json
{
  "timestamp": "2026-06-04T00:00:00Z",
  "event_type": "PLANNING",
  "title": "Sprint Plan Generated",
  "summary": "Generated 2 sprints with 11 tasks."
}
```

Reasoning payloads must not include:

```txt
raw prompts
chain-of-thought
hidden traces
provider responses
large transcript excerpts
```

## 4. Workspace Update Events

Workspace update events tell API consumers when authoritative state is available or refreshed.

Required events:

```txt
workspace.assembled
workspace.persisted
workspace.updated
```

For generate-plan streaming, `workspace.updated` should be emitted only after persistence succeeds.

The payload should include either:

```json
{
  "workspace_id": "string",
  "status": "persisted"
}
```

or, for the final event only:

```json
{
  "workspace": {}
}
```

The first implementation should avoid streaming large partial workspace snapshots after every stage.

## 5. Pipeline Checkpoints

Checkpoint events expose deterministic stage validation results.

Required events:

```txt
checkpoint.passed
checkpoint.failed
```

Checkpoint event payload:

```json
{
  "workspace_id": "string",
  "stage": "planner",
  "code": "PLANNER_OUTPUT_VALID",
  "status": "passed",
  "message": "Planner output includes tasks and sprints."
}
```

Failure payload:

```json
{
  "workspace_id": "string",
  "stage": "retrieval",
  "code": "RETRIEVAL_TOTAL_FAILURE",
  "status": "failed",
  "message": "Employee retrieval failed for all planner tasks."
}
```

Checkpoint failures should be followed by `workflow.failed` and stream termination.

---

# Supported Events

The first implementation must support these event names:

```txt
workflow.started
workflow.completed
workflow.failed
stage.started
stage.completed
checkpoint.passed
checkpoint.failed
reasoning.generated
workspace.assembled
workspace.persisted
workspace.updated
stream.keepalive
```

Do not add speculative event names until a consuming workflow requires them.

---

# Stream Event Contract

Update or extend `models/streaming/event.py`.

Recommended Pydantic model:

```python
class StreamEvent(BaseModel):
    event: str
    timestamp: str
    workspace_id: str | None = None
    sequence: int
    payload: dict[str, Any]
```

If keeping the existing dataclass, add equivalent fields without breaking imports.

Rules:

```txt
event must be one of the supported event names
timestamp must be ISO 8601 UTC
sequence starts at 1 and increments per stream
payload must be JSON serializable
workspace_id is required after workflow.started
```

---

# Event Payload Contracts

## Workflow Started

```json
{
  "workspace_id": "string",
  "transcript_received": true
}
```

## Stage Started

```json
{
  "workspace_id": "string",
  "stage": "planning",
  "label": "Generating sprint plan",
  "progress": 0.25
}
```

## Stage Completed

```json
{
  "workspace_id": "string",
  "stage": "planning",
  "label": "Sprint plan generated",
  "progress": 0.35
}
```

## Reasoning Generated

```json
{
  "workspace_id": "string",
  "reasoning": {
    "timestamp": "2026-06-04T00:00:00Z",
    "event_type": "PLANNING",
    "title": "Sprint Plan Generated",
    "summary": "Generated 2 sprints with 11 tasks."
  }
}
```

## Workspace Persisted

```json
{
  "workspace_id": "string",
  "status": "persisted"
}
```

## Workspace Updated

```json
{
  "workspace": {}
}
```

## Workflow Failed

```json
{
  "workspace_id": "string",
  "stage": "assignment",
  "code": "ASSIGNMENT_COUNT_MISMATCH",
  "message": "Assignment output count does not match planner task count."
}
```

---

# Stage Model

Use a fixed stage list for progress calculations.

```txt
clarification
planner
retrieval
assignment
evaluation
validation
assembly
persistence
```

Recommended progress values:

| Stage | Started | Completed |
|---|---:|---:|
| clarification | 0.05 | 0.12 |
| planner | 0.12 | 0.30 |
| retrieval | 0.30 | 0.45 |
| assignment | 0.45 | 0.62 |
| evaluation | 0.62 | 0.74 |
| validation | 0.74 | 0.84 |
| assembly | 0.84 | 0.92 |
| persistence | 0.92 | 0.98 |
| workflow completed | - | 1.00 |

Progress values are client display hints only.

---

# Backend Architecture

## New Backend Files

```txt
app/streaming/
  __init__.py
  event_encoder.py
  event_publisher.py
  stage_progress.py

app/api/
  plan_stream.py

tests/streaming/
  __init__.py
  test_event_encoder.py
  test_event_publisher.py
  test_stage_progress.py
  test_plan_stream_route.py
```

## Updated Backend Files

```txt
app/orchestration/planner_pipeline.py
app/api/plan.py
app/main.py
models/streaming/event.py
models/streaming/__init__.py
models/api/api_models.py
context/phase-2/progress-tracker.md
docs/api-contracts.md
```

Do not modify:

```txt
LLM provider plumbing
Chroma internals
SQLite repository internals unless a test exposes a streaming-specific persistence issue
ui/
frontend generated UI components
Docker base files
```

---

# Streaming Publisher

Create `app/streaming/event_publisher.py`.

Responsibility:
- collect events
- assign sequence numbers
- format events through the encoder
- expose an async iterator for FastAPI `StreamingResponse`

Suggested interface:

```python
class StreamEventPublisher:
    def __init__(self) -> None: ...

    def emit(
        self,
        event: str,
        payload: dict[str, Any],
        workspace_id: str | None = None,
    ) -> StreamEvent: ...

    def keepalive(self, workspace_id: str | None = None) -> StreamEvent: ...
```

The publisher should not know pipeline business logic.

---

# Event Encoder

Create `app/streaming/event_encoder.py`.

Responsibility:
- serialize `StreamEvent`
- format valid SSE frames
- prevent non-JSON payloads

Suggested interface:

```python
def encode_sse_event(event: StreamEvent) -> str:
    ...
```

Output:

```txt
event: workflow.started
data: {"event":"workflow.started","timestamp":"...","sequence":1,"workspace_id":"...","payload":{...}}

```

Rules:

```txt
Do not pretty-print JSON.
Do not include Python repr output.
Always include a blank line after each event.
```

---

# Orchestrator Integration

Extend `PlannerPipelineOrchestrator` without duplicating pipeline logic.

Recommended approach:

```python
def run(
    self,
    transcript: str,
    event_sink: Callable[[StreamEvent], None] | None = None,
) -> WorkspaceStateSchema:
    ...
```

or:

```python
def run_with_events(self, transcript: str) -> Iterator[StreamEvent]:
    ...
```

Preferred first implementation:

```txt
Add optional event sink to the existing run method.
Keep POST /api/generate-plan behavior unchanged by passing no event sink.
```

The orchestrator emits events at deterministic boundaries only:

```txt
before each stage
after each stage
after each reasoning event is created
after each checkpoint passes
when checkpoint fails
after workspace assembly
after persistence succeeds
when workflow completes
when workflow fails
```

Do not emit events from internal assigner, retriever, evaluation, or validation modules in this task.

---

# Streaming API Route

Create `app/api/plan_stream.py`.

Endpoint:

```python
@router.post("/generate-plan/stream")
async def generate_plan_stream(request: GeneratePlanRequest) -> StreamingResponse:
    ...
```

Behavior:

1. Validate request payload.
2. Instantiate normal planning dependencies.
3. Create `StreamEventPublisher`.
4. Run `PlannerPipelineOrchestrator.run(transcript, event_sink=publisher.emit)`.
5. Yield encoded SSE events as they are emitted.
6. Emit final `workspace.updated` with the completed workspace.
7. Emit `workflow.completed`.
8. On `PipelineStageError`, emit `checkpoint.failed` and `workflow.failed`.
9. On unexpected `PipelineError`, emit `workflow.failed`.
10. Close the stream.

Implementation note:

The first implementation may run the pipeline synchronously inside an async generator if tests verify events are yielded in order. Avoid adding background queues unless necessary.

---

# Backend-Only Boundary

This implementation must stop at the backend streaming contract.

Allowed deliverables:

```txt
FastAPI SSE route
backend stream event model
backend SSE encoder
backend event publisher
backend stage progress helper
orchestrator event-sink integration
backend tests
API contract documentation
progress tracker update
```

Disallowed deliverables:

```txt
frontend SSE client
frontend TypeScript streaming types
frontend hooks
frontend workspace panel wiring
frontend loading states
frontend reasoning timeline updates
frontend generated type updates
```

Frontend consumption of the stream should be handled by a future feature spec after the backend streaming contract is implemented and reviewed.

---

# Error Handling

## Checkpoint Failure

When a checkpoint fails:

```txt
emit checkpoint.failed
emit workflow.failed
stop stream
do not persist workspace
```

## Persistence Failure

When persistence fails:

```txt
emit checkpoint.failed with WORKSPACE_PERSISTENCE_FAILED
emit workflow.failed
stop stream
do not emit workspace.updated
```

## Client Disconnect

If the client disconnects:

```txt
stop yielding events
allow current synchronous pipeline step to finish if cancellation is not safe
log disconnect at info level
do not corrupt workspace persistence
```

## Streaming Encoder Failure

If an event cannot be serialized:

```txt
log error
emit workflow.failed if possible
stop stream
```

---

# Logging Requirements

Use `utils/logger.py`.

Required logs:

```txt
SSE stream opened - workspace_id={workspace_id}
SSE event emitted - workspace_id={workspace_id} event={event} sequence={sequence}
SSE stream completed - workspace_id={workspace_id}
SSE stream failed - workspace_id={workspace_id} stage={stage} code={code}
SSE client disconnected - workspace_id={workspace_id}
```

Do not log:

```txt
raw transcript
raw prompts
LLM responses
secrets
full workspace payloads
```

---

# Test Requirements

## Event Encoder Tests

Required cases:

```txt
encodes event name
encodes compact JSON data
includes blank line terminator
rejects non-serializable payloads
preserves sequence number
```

## Event Publisher Tests

Required cases:

```txt
first event has sequence 1
sequence increments per emitted event
timestamp is ISO 8601 UTC
workspace_id is included when provided
keepalive emits stream.keepalive
payload is stored unchanged
```

## Stage Progress Tests

Required cases:

```txt
all supported stages have start and completed progress values
progress values are monotonic
workflow.completed progress is 1.0
unknown stage raises controlled error or returns safe fallback
```

## Orchestrator Streaming Tests

Required cases:

```txt
run emits workflow.started
run emits stage.started before each stage
run emits stage.completed after each successful stage
run emits checkpoint.passed after planner validation succeeds
run emits checkpoint.failed on planner empty output
run emits reasoning.generated after each reasoning event
run emits workspace.assembled before persistence
run emits workspace.persisted after persistence
run emits workflow.completed after success
existing run without event_sink still returns workspace unchanged
```

## API Route Tests

Required cases:

```txt
POST /api/generate-plan/stream returns text/event-stream
successful stream includes workflow.started
successful stream includes workspace.updated with final workspace
successful stream ends with workflow.completed
checkpoint failure stream includes workflow.failed
non-streaming POST /api/generate-plan remains unchanged
```

Use mocked pipeline dependencies. Do not call real Groq, Ollama, Chroma, or SQLite where unit tests can isolate behavior.

---

# Manual Verification Checklist

Run the backend and call:

```txt
POST /api/generate-plan/stream
```

Verify response headers:

```txt
Content-Type: text/event-stream
Cache-Control: no-cache
```

Verify event order includes:

```txt
workflow.started
stage.started clarification
stage.completed clarification
reasoning.generated ANALYSIS
stage.started planner
checkpoint.passed planner
reasoning.generated PLANNING
stage.started retrieval
checkpoint.passed retrieval
reasoning.generated RETRIEVAL
stage.started assignment
checkpoint.passed assignment
reasoning.generated ASSIGNMENT
stage.started evaluation
reasoning.generated EVALUATION
stage.started validation
reasoning.generated VALIDATION
workspace.assembled
workspace.persisted
workspace.updated
workflow.completed
```

Verify final workspace can be fetched:

```txt
GET /api/workspace/{workspace_id}
```

Verify logs do not contain:

```txt
raw transcript
raw prompts
chain-of-thought
LLM provider responses
```

---

# Implementation Order

Follow this order exactly:

1. Review existing `models/streaming/event.py`.
2. Add or update the backend `StreamEvent` contract with sequence and workspace fields.
3. Add `app/streaming/stage_progress.py`.
4. Add `app/streaming/event_encoder.py`.
5. Add `app/streaming/event_publisher.py`.
6. Add unit tests for stage progress, encoding, and publisher behavior.
7. Extend `PlannerPipelineOrchestrator.run` with an optional event sink.
8. Emit progress, checkpoint, reasoning, workspace, and workflow lifecycle events from orchestrator boundaries.
9. Add orchestration streaming tests with mocked dependencies.
10. Add `app/api/plan_stream.py`.
11. Register the streaming router in `app/main.py`.
12. Add route tests for successful and failed streams.
13. Update `docs/api-contracts.md` with the streaming endpoint and event contracts.
14. Run focused streaming and orchestration tests.
15. Run the full backend pytest suite.
16. Update `context/phase-2/progress-tracker.md`.

Do not modify frontend files.
Do not add queues before proving the direct SSE path is insufficient.
Do not change the final workspace API response.

---

# Acceptance Criteria

Implementation is complete only when:

1. `POST /api/generate-plan/stream` streams valid SSE frames.
2. `POST /api/generate-plan` remains backward compatible.
3. Stream events include sequence numbers and ISO 8601 UTC timestamps.
4. Progress events are emitted for every pipeline stage.
5. Reasoning events are emitted as summarized safe artifacts only.
6. Checkpoint pass/failure events are emitted at deterministic pipeline boundaries.
7. Workspace update event is emitted only after persistence succeeds.
8. Final streamed workspace matches the workspace returned by `GET /api/workspace/{workspace_id}`.
9. Pipeline failures emit `workflow.failed` before stream termination.
10. Streaming failures do not corrupt persisted workspace state.
11. Backend tests cover event encoding, publishing, stage progress, orchestrator event emission, and streaming route behavior.
12. Full backend pytest suite passes.
13. API documentation is updated.
14. Progress tracker is updated.
15. No files under `ui/` are modified.

---

# Known Risks

Risk: A synchronous pipeline may not yield events until the function returns if implemented incorrectly.

Mitigation:

```txt
Use an event publisher or generator design verified by route tests that inspect streamed chunks in order.
```

Risk: Large final workspace payloads may be expensive to stream.

Mitigation:

```txt
Emit the full workspace only once at workspace.updated. Use workspace_id-only events for intermediate updates.
```

Risk: SSE clients may disconnect during long LLM calls.

Mitigation:

```txt
Log disconnects and avoid unsafe mid-stage cancellation in the first implementation.
```

Risk: Event names may drift from future frontend expectations.

Mitigation:

```txt
Centralize supported event names in one backend module and document them in `docs/api-contracts.md`.
```

---

# Explicit Non-Goals

This task does not implement:

```txt
WebSockets
background job queues
resumable pipeline execution
multi-user collaboration
live collaborative workspace state
partial workspace persistence
repair workflow execution
conversational editing streams
Trello export streaming
frontend SSE client
frontend TypeScript streaming types
frontend hooks
frontend workspace integration
frontend redesign
raw model reasoning display
LLM-based checkpoint evaluation
```

---

# Definition Of Done

The planning workflow should feel observable while remaining deterministic and maintainable.

For a normal generate-plan request:

```txt
API consumers can observe each pipeline stage through SSE.
API consumers receive safe reasoning summaries as they are created.
API consumers receive checkpoint outcomes.
API consumers receive the final workspace only after successful persistence.
The existing workspace retrieval API remains authoritative.
```

The implementation should improve:

```txt
responsiveness
trust
debuggability
workflow transparency
backend readiness for future live planning UI
```

without adding:

```txt
new infrastructure
hidden orchestration behavior
frontend changes
frontend business logic
chain-of-thought exposure
state duplication
```
