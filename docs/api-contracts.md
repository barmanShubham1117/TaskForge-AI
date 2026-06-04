# API Contracts

## POST /generate-plan

Request:

```json
{
  "transcript": "string"
}
```

Response:

```json
{
  "workspace": { /* WorkspaceState */ }
}
```

## POST /generate-plan/stream

Streams planning workflow progress as Server-Sent Events.

Request:

```json
{
  "transcript": "string"
}
```

Response headers:

```txt
Content-Type: text/event-stream
Cache-Control: no-cache
Connection: keep-alive
```

Event frame:

```txt
event: workflow.started
data: {"event":"workflow.started","timestamp":"2026-06-04T00:00:00Z","workspace_id":"workspace-id","sequence":1,"payload":{}}

```

Stream events are informational only. `WorkspaceState` remains authoritative.

Browser clients may send an `OPTIONS` preflight before the streaming `POST`.
The backend allows local Vite frontend origins:

```txt
http://localhost:5173
http://127.0.0.1:5173
```

## POST /clarification

Analyzes a transcript for missing planning context before sprint generation.
This route is optional for clients; users may skip answering questions and continue planning.

Request:

```json
{
  "transcript": "string"
}
```

Response:

```json
{
  "missing_fields": ["timeline", "priorities"],
  "questions": [
    {
      "field": "timeline",
      "question": "What is the expected delivery timeline or sprint duration for this project?"
    }
  ],
  "has_gaps": true
}
```

## GET /workspace/{id}

Response:

```json
{
  "workspace": { /* WorkspaceState */ }
}
```

## GET /workspaces

Returns minimal persisted workspace summaries for workspace selection.
Clients should call `GET /workspace/{id}` to hydrate the full selected workspace.

Response:

```json
{
  "workspaces": [
    {
      "workspace_id": "string",
      "workspace_name": "string | null",
      "project_name": "string",
      "created_at": "string | null",
      "updated_at": "string | null",
      "status_phase": "complete",
      "sprint_count": 2,
      "task_count": 14,
      "warning_count": 1
    }
  ],
  "total": 1
}
```

## POST /operations

Request:

```json
{
  "workspace_id": "string",
  "operation": { /* Operation */ }
}
```

Response:

```json
{
  "workspace": { /* WorkspaceState */ }
}
```

## POST /export/trello

Request:

```json
{
  "workspace_id": "string",
  "api_key": "string",
  "token": "string"
}
```

Response:

```json
{
  "export_id": "string"
}
```

## SSE Events

Backend streaming events emitted by `POST /generate-plan/stream`:

- `workflow.started`
- `workflow.completed`
- `workflow.failed`
- `stage.started`
- `stage.completed`
- `checkpoint.passed`
- `checkpoint.failed`
- `reasoning.generated`
- `workspace.assembled`
- `workspace.persisted`
- `workspace.updated`
- `stream.keepalive`

Event envelope:

```json
{
  "event": "string",
  "timestamp": "string",
  "workspace_id": "string | null",
  "sequence": 1,
  "payload": {}
}
```

Common payload shapes:

```json
{
  "workspace_id": "string",
  "stage": "planner",
  "label": "Generating sprint plan",
  "progress": 0.12
}
```

```json
{
  "workspace_id": "string",
  "stage": "planner",
  "code": "PLANNER_OUTPUT_VALID",
  "status": "passed",
  "message": "Planner output includes tasks and sprints."
}
```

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

```json
{
  "workspace": { /* WorkspaceState */ }
}
```

## Evaluation metric units

`WorkspaceState.evaluation` currently contains mixed-unit values:

| Field | Unit |
|---|---|
| `context_relevance` | Ratio from `0.0` to `1.0` |
| `assignment_confidence` | Ratio from `0.0` to `1.0` |
| `retrieval_precision` | Ratio from `0.0` to `1.0` |
| `sprint_balance` | Score from `0.0` to `100.0` |
| `workload_distribution` | Story-point standard deviation |

Frontend clients must not blindly multiply every metric by 100.

## Error format

```json
{
  "error": "string",
  "message": "string",
  "code": "string"
}
```
