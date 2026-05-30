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

Events emitted (informational only):

- `workflow.started`
- `clarification.generated`
- `planning.started`
- `planning.completed`
- `assignment.started`
- `assignment.completed`
- `evaluation.completed`
- `repair.triggered`
- `workspace.updated`
- `export.started`
- `export.completed`

Event envelope:

```json
{
  "event": "string",
  "timestamp": "string",
  "payload": {}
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
