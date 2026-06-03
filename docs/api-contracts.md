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

## GET /workspace/{id}

Response:

```json
{
  "workspace": { /* WorkspaceState */ }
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

## Error format

```json
{
  "error": "string",
  "message": "string",
  "code": "string"
}
```
