# Feature Spec 21: Trello Export System

## Status
- Designed

## Goal
Enable users to export a persisted `WorkspaceState` into Trello by providing a Trello API key and token at export time. TaskForge AI must create a Trello board for the workspace project, create one Trello list per sprint, and create task cards that preserve the delivery plan metadata, assignment context, dependency information, sprint placement, and concise reasoning summaries.

The export workflow must feel like a professional AI delivery planning handoff:
- the user confirms exactly what will be exported,
- backend validation catches incomplete or risky workspace data before contacting Trello,
- progress streams through SSE as board, list, and card creation proceeds,
- partial failures are visible and recoverable,
- export history is attached to workspace metadata without storing Trello credentials,
- and the implementation remains provider-ready for future export targets.

## User Value
- Users can move from AI-generated sprint planning to a production Trello board without manual copy/paste.
- Sprint structure, ownership, estimates, priorities, dependencies, and reasoning summaries survive the handoff.
- Export progress is observable, making long external API operations feel trustworthy.
- Export attempts become auditable through workspace history.
- Trello remains optional and request-scoped, preserving the lightweight Phase-2 deployment model.

## Dependencies
- Task 11: Planner Pipeline Orchestrator
- Task 13: Workspace Persistence Integration
- Task 15: Backend SSE Streaming
- Task 16: Frontend Generate Sprint Plan SSE Integration
- Task 17: Workspace Listing and Frontend Get Workspace Integration
- Task 18: Conversational Sprint Editing, for edited workspace export
- Task 19: Self-Healing Planning, for repair history and warning-aware validation
- Existing `WorkspaceStateSchema` persistence model
- Existing frontend `WorkspaceContext`
- Existing API response and SSE event patterns

## Non-Negotiable Constraints
1. `WorkspaceState` remains the single source of truth for export input.
2. Export must be an isolated workflow callable independently from generate, evaluate, validate, repair, and edit.
3. Trello credentials must be request-scoped by default and must never be persisted, logged, streamed, or included in workspace history.
4. Permanent credential storage is out of scope unless the user explicitly configures a future secure credential store.
5. Frontend must not contain Trello orchestration logic or card/list creation behavior.
6. Export validation must run before calling Trello.
7. Export should not mutate `plan`, `evaluation`, `warnings`, `operations_history`, or `repair_actions`.
8. Export may update workspace metadata with safe export records and `updated_at`.
9. SSE progress events must expose safe operational status only, never secrets or raw Trello auth data.
10. Card descriptions must include concise reasoning summaries, not raw chain-of-thought or prompts.
11. Failed exports must not invalidate or corrupt the workspace.
12. Partial Trello failures must be represented as structured export results.
13. Export must use a repository-style plug-in architecture. The export pipeline depends on a provider-agnostic repository interface, not directly on Trello.
14. Trello must be implemented as one repository/provider adapter behind that interface.
15. Jira, GitHub Projects, Linear, or other project-management tools should require a new adapter and provider registration only, with no or minimal changes to workspace validation, export mapping, orchestration, SSE event contracts, and frontend workflow state.
16. Existing generate-plan, workspace hydration, listing, editing, repair, and employee APIs must remain backward compatible.

## Scope

### Backend
- Add export repository contracts and Trello-specific adapter request/response models.
- Add export status, export item, export history, and export error models.
- Add workspace export validation rules.
- Add an export orchestration pipeline that:
  - loads a persisted workspace,
  - validates workspace export readiness,
  - validates Trello credentials by calling Trello member/token endpoints,
  - creates or reuses a Trello board depending on request mode,
  - creates sprint lists,
  - creates task cards,
  - streams progress through SSE,
  - records safe export history in workspace metadata,
  - persists the metadata update,
  - and returns a structured export result.
- Add a Trello export repository responsible for translating provider-neutral export operations into Trello HTTP calls.
- Add a provider registry/factory so routes and pipelines resolve export providers by `provider` instead of importing Trello directly.
- Add repository updates for metadata-only persistence where feasible.
- Add audit-safe logging for export stages.
- Add focused backend tests for validation, mapping, Trello client behavior, retries, partial failure handling, SSE event encoding, orchestration, and route contracts.

### Frontend
- Add export entry points in the top navigation and workspace action area.
- Add a Trello configuration modal with credential input, validation, confirmation, progress, and result states.
- Add typed export API contracts and an SSE export client.
- Add export hooks that consume backend SSE events and update UI state.
- Add export history rendering from workspace metadata.
- Keep all workspace state updates backend-owned.
- Show success, partial success, failure, retry, and cancellation-safe states.
- Preserve the sprint canvas as the main workspace surface.

## Explicit Non-Goals
- No Jira, GitHub Projects, Asana, Linear, or Slack export implementation.
- No multi-user credential vault.
- No OAuth flow in the first Trello export slice.
- No permanent Trello credential storage by default.
- No frontend-only Trello API calls.
- No background worker infrastructure.
- No WebSockets.
- No automatic export after generation.
- No export-driven workspace repair or regeneration.
- No syncing changes back from Trello into TaskForge AI.
- No bidirectional Trello synchronization.
- No Trello member assignment by email unless an explicit safe mapping is added later.
- No raw LLM reasoning, prompt text, or chain-of-thought in cards.
- No destructive cleanup of Trello boards/lists/cards after partial failure.

## Export Behavior Summary

Input:
```txt
Persisted WorkspaceState + request-scoped Trello API key/token + export options
```

Output:
```txt
Trello board + sprint lists + task cards + safe export history metadata
```

Default Trello structure:
```txt
Board: {project_name} - TaskForge Plan
List: {sprint.title}
Card: {task.title}
```

Each Trello card must include:
- task title,
- task description,
- assignee,
- priority,
- story points,
- dependencies,
- sprint information,
- concise reasoning summary,
- TaskForge task ID,
- export timestamp.

## Export Modes

### CREATE_NEW_BOARD
Default mode. Create a new Trello board and export all sprint lists and task cards into it.

Rules:
- Board name is generated from `workspace.plan.project_name`.
- Board name may be overridden by the user.
- Export must fail before creating any Trello resource if workspace validation fails.
- Existing Trello boards are not searched unless explicitly requested by a later feature.

### APPEND_TO_EXISTING_BOARD
Deferred unless Trello board selection is implemented.

Rules:
- Recognize as future provider capability.
- Do not implement in the first slice unless board lookup and selection are explicitly added.
- If requested before support exists, return `EXPORT_MODE_UNSUPPORTED`.

### DRY_RUN
Optional but recommended for backend validation.

Rules:
- Validate workspace and credentials shape locally.
- Do not call Trello.
- Return export preview: board name, list count, card count, warnings, and validation errors.
- Useful for tests and future confirmation UI.

## Backend API Contracts

### Start Streaming Export
`POST /api/workspace/{workspace_id}/export/trello/stream`

This is the primary frontend route. It returns an SSE stream using the existing event envelope style.

Request:
```json
{
  "provider": "trello",
  "mode": "CREATE_NEW_BOARD",
  "credentials": {
    "api_key": "trello-api-key",
    "token": "trello-token"
  },
  "options": {
    "board_name": "TaskForge AI Phase 2 - TaskForge Plan",
    "include_reasoning_summary": true,
    "include_dependencies": true,
    "include_story_points": true,
    "include_priority": true,
    "include_assignee": true,
    "card_label_strategy": "priority",
    "failure_policy": "continue_cards",
    "idempotency_key": "export-20260604-001"
  }
}
```

Success stream completion event:
```json
{
  "event": "export.completed",
  "sequence": 18,
  "workspace_id": "workspace-123",
  "timestamp": "2026-06-04T12:04:00Z",
  "payload": {
    "export_id": "exp-workspace-123-20260604-120000",
    "provider": "trello",
    "status": "completed",
    "board": {
      "id": "trello-board-id",
      "name": "TaskForge AI Phase 2 - TaskForge Plan",
      "url": "https://trello.com/b/abc123/project"
    },
    "summary": {
      "sprints_total": 3,
      "sprints_exported": 3,
      "tasks_total": 24,
      "cards_created": 24,
      "cards_failed": 0
    },
    "errors": []
  }
}
```

Partial success completion event:
```json
{
  "event": "export.completed",
  "sequence": 22,
  "workspace_id": "workspace-123",
  "timestamp": "2026-06-04T12:04:00Z",
  "payload": {
    "export_id": "exp-workspace-123-20260604-120000",
    "provider": "trello",
    "status": "partial_success",
    "board": {
      "id": "trello-board-id",
      "name": "TaskForge AI Phase 2 - TaskForge Plan",
      "url": "https://trello.com/b/abc123/project"
    },
    "summary": {
      "sprints_total": 3,
      "sprints_exported": 3,
      "tasks_total": 24,
      "cards_created": 21,
      "cards_failed": 3
    },
    "errors": [
      {
        "code": "TRELLO_CARD_CREATE_FAILED",
        "message": "Failed to create 3 cards after retry.",
        "target": {
          "task_ids": ["task-auth-4", "task-api-7", "task-qa-2"]
        },
        "recoverable": true
      }
    ]
  }
}
```

Failure event:
```json
{
  "event": "export.failed",
  "sequence": 5,
  "workspace_id": "workspace-123",
  "timestamp": "2026-06-04T12:01:00Z",
  "payload": {
    "export_id": "exp-workspace-123-20260604-120000",
    "provider": "trello",
    "status": "failed",
    "stage": "credential_validation",
    "errors": [
      {
        "code": "TRELLO_AUTH_FAILED",
        "message": "Trello rejected the provided API key or token.",
        "target": {},
        "recoverable": true
      }
    ]
  }
}
```

Rules:
- Request credentials must be accepted only over HTTPS in production deployment guidance.
- The route must stream all events using `text/event-stream`.
- The route must not return raw Trello error bodies if they contain sensitive data.
- All terminal events must include `export_id`, `provider`, `status`, and safe structured errors.

### Start Non-Streaming Export
`POST /api/workspace/{workspace_id}/export/trello`

Use for backend tests, simple clients, and fallback if SSE is unavailable.

Request:
```json
{
  "provider": "trello",
  "mode": "CREATE_NEW_BOARD",
  "credentials": {
    "api_key": "trello-api-key",
    "token": "trello-token"
  },
  "options": {
    "board_name": "TaskForge AI Phase 2 - TaskForge Plan",
    "failure_policy": "continue_cards",
    "idempotency_key": "export-20260604-001"
  }
}
```

Success response:
```json
{
  "success": true,
  "data": {
    "export_id": "exp-workspace-123-20260604-120000",
    "provider": "trello",
    "status": "completed",
    "board": {
      "id": "trello-board-id",
      "name": "TaskForge AI Phase 2 - TaskForge Plan",
      "url": "https://trello.com/b/abc123/project"
    },
    "lists": [
      {
        "sprint_id": "sprint-1",
        "trello_list_id": "list-1",
        "name": "Sprint 1"
      }
    ],
    "cards": [
      {
        "task_id": "task-auth-1",
        "sprint_id": "sprint-1",
        "trello_card_id": "card-1",
        "url": "https://trello.com/c/card1"
      }
    ],
    "summary": {
      "sprints_total": 1,
      "sprints_exported": 1,
      "tasks_total": 1,
      "cards_created": 1,
      "cards_failed": 0
    }
  },
  "warnings": [],
  "errors": [],
  "metadata": {
    "workspace_metadata_updated": true,
    "credentials_persisted": false
  }
}
```

Validation failure response:
```json
{
  "success": false,
  "data": null,
  "warnings": [],
  "errors": [
    {
      "code": "WORKSPACE_EXPORT_VALIDATION_FAILED",
      "message": "Workspace must contain at least one sprint with at least one task before export.",
      "target": {
        "workspace_id": "workspace-123"
      },
      "recoverable": true
    }
  ],
  "metadata": {
    "export_status": "validation_failed",
    "credentials_persisted": false
  }
}
```

### Validate Export Readiness
`POST /api/workspace/{workspace_id}/export/trello/validate`

Use for pre-confirmation UI. This route must not create Trello resources.

Request:
```json
{
  "provider": "trello",
  "mode": "CREATE_NEW_BOARD",
  "credentials": {
    "api_key": "trello-api-key",
    "token": "trello-token"
  },
  "options": {
    "board_name": "TaskForge AI Phase 2 - TaskForge Plan",
    "validate_credentials": true
  }
}
```

Response:
```json
{
  "success": true,
  "data": {
    "workspace_id": "workspace-123",
    "provider": "trello",
    "ready": true,
    "preview": {
      "board_name": "TaskForge AI Phase 2 - TaskForge Plan",
      "sprint_count": 3,
      "task_count": 24,
      "estimated_cards": 24
    },
    "checks": [
      {
        "code": "WORKSPACE_HAS_TASKS",
        "status": "passed",
        "message": "Workspace contains exportable tasks."
      },
      {
        "code": "TRELLO_CREDENTIALS_VALID",
        "status": "passed",
        "message": "Trello credentials were accepted."
      }
    ]
  },
  "warnings": [],
  "errors": [],
  "metadata": {
    "trello_resources_created": false,
    "credentials_persisted": false
  }
}
```

### List Export History
`GET /api/workspace/{workspace_id}/exports`

Returns safe export history from workspace metadata.

Response:
```json
{
  "success": true,
  "data": {
    "workspace_id": "workspace-123",
    "exports": [
      {
        "export_id": "exp-workspace-123-20260604-120000",
        "provider": "trello",
        "status": "completed",
        "started_at": "2026-06-04T12:00:00Z",
        "completed_at": "2026-06-04T12:04:00Z",
        "board": {
          "id": "trello-board-id",
          "name": "TaskForge AI Phase 2 - TaskForge Plan",
          "url": "https://trello.com/b/abc123/project"
        },
        "summary": {
          "sprints_exported": 3,
          "cards_created": 24,
          "cards_failed": 0
        }
      }
    ]
  },
  "warnings": [],
  "errors": [],
  "metadata": {}
}
```

## SSE Event Contract

Reuse the existing backend stream envelope style:
```json
{
  "event": "export.progress",
  "sequence": 7,
  "workspace_id": "workspace-123",
  "timestamp": "2026-06-04T12:02:00Z",
  "payload": {}
}
```

Supported events:
```txt
export.started
export.validation.passed
export.validation.failed
export.credentials.validated
export.board.creating
export.board.created
export.list.creating
export.list.created
export.card.creating
export.card.created
export.card.failed
export.progress
export.history.updated
export.completed
export.failed
export.cancelled
```

### `export.started`
```json
{
  "export_id": "exp-workspace-123-20260604-120000",
  "provider": "trello",
  "mode": "CREATE_NEW_BOARD",
  "stage": "initializing",
  "total_steps": 29
}
```

### `export.progress`
```json
{
  "export_id": "exp-workspace-123-20260604-120000",
  "stage": "creating_cards",
  "message": "Creating Trello cards for Sprint 2.",
  "completed_units": 13,
  "total_units": 29,
  "percent": 45
}
```

### `export.list.created`
```json
{
  "export_id": "exp-workspace-123-20260604-120000",
  "sprint_id": "sprint-2",
  "trello_list_id": "list-2",
  "name": "Sprint 2"
}
```

### `export.card.created`
```json
{
  "export_id": "exp-workspace-123-20260604-120000",
  "task_id": "task-auth-1",
  "sprint_id": "sprint-1",
  "trello_card_id": "card-1",
  "url": "https://trello.com/c/card1"
}
```

Rules:
- Events must have monotonically increasing sequence numbers.
- Events must include `workspace_id` whenever known.
- Events must be JSON-serializable.
- Events must not include API keys, tokens, request headers, or full Trello error payloads.
- Frontend should tolerate unknown future export events.
- Terminal events are `export.completed`, `export.failed`, and `export.cancelled`.

## Backend Models

Recommended new files:
```txt
models/export/base.py
models/export/trello.py
models/export/status.py
models/export/history.py
models/api/export.py
```

### Provider-Agnostic Models
```python
class ExportProvider(str, Enum):
    TRELLO = "trello"

class ExportMode(str, Enum):
    CREATE_NEW_BOARD = "CREATE_NEW_BOARD"
    APPEND_TO_EXISTING_BOARD = "APPEND_TO_EXISTING_BOARD"
    DRY_RUN = "DRY_RUN"

class ExportStatus(str, Enum):
    PENDING = "pending"
    VALIDATING = "validating"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    PARTIAL_SUCCESS = "partial_success"
    FAILED = "failed"
    CANCELLED = "cancelled"
    VALIDATION_FAILED = "validation_failed"

class ExportFailurePolicy(str, Enum):
    FAIL_FAST = "fail_fast"
    CONTINUE_CARDS = "continue_cards"
```

### Trello Credential Model
```python
class TrelloCredentials(BaseModel):
    api_key: SecretStr
    token: SecretStr
```

Rules:
- Use `SecretStr` or equivalent secret-safe representation.
- Do not call `.get_secret_value()` outside the Trello client boundary except for direct request construction.
- Pydantic dumps and logs must not reveal credential values.

### Export Options
```python
class TrelloExportOptions(BaseModel):
    board_name: str | None = None
    include_reasoning_summary: bool = True
    include_dependencies: bool = True
    include_story_points: bool = True
    include_priority: bool = True
    include_assignee: bool = True
    card_label_strategy: Literal["none", "priority"] = "priority"
    failure_policy: ExportFailurePolicy = ExportFailurePolicy.CONTINUE_CARDS
    idempotency_key: str | None = None
```

Validation:
- `board_name` max length: 128 characters after trimming.
- `idempotency_key` max length: 128 characters.
- Boolean include flags default to preserving all task metadata.

### Export History Record
```json
{
  "export_id": "exp-workspace-123-20260604-120000",
  "provider": "trello",
  "status": "completed",
  "mode": "CREATE_NEW_BOARD",
  "started_at": "2026-06-04T12:00:00Z",
  "completed_at": "2026-06-04T12:04:00Z",
  "board": {
    "id": "trello-board-id",
    "name": "TaskForge AI Phase 2 - TaskForge Plan",
    "url": "https://trello.com/b/abc123/project"
  },
  "summary": {
    "sprints_total": 3,
    "sprints_exported": 3,
    "tasks_total": 24,
    "cards_created": 24,
    "cards_failed": 0
  },
  "errors": []
}
```

Workspace metadata extension:
```json
{
  "metadata": {
    "workspace_id": "workspace-123",
    "workspace_name": "TaskForge AI Phase 2",
    "owner": null,
    "created_at": "2026-06-04T11:50:00Z",
    "updated_at": "2026-06-04T12:04:00Z",
    "clarification": {},
    "exports": []
  }
}
```

Rules:
- Add `exports: list[ExportHistoryRecord] = []` to the Pydantic workspace metadata schema if implementation requires typed storage.
- Frontend generated types must be regenerated after metadata schema changes.
- Do not store credentials, token scopes, or request headers in export history.
- Store Trello board/card/list IDs and URLs only when Trello successfully returns them.
- Keep history append-only except for bounded retention if added later.

## Trello Mapping Rules

### Board
Default board name:
```txt
{workspace.plan.project_name} - TaskForge Plan
```

Fallbacks:
```txt
workspace.metadata.workspace_name
workspace.workspace_id
"TaskForge Export"
```

Board description:
```txt
Generated by TaskForge AI from workspace {workspace_id}.
Sprints: {sprint_count}
Tasks: {task_count}
Exported: {timestamp}
```

### Lists
Create one Trello list per sprint in workspace order.

List name:
```txt
{sprint.title}
```

If duplicate list names exist, append sprint ID suffix:
```txt
Sprint 1 (sprint-1)
```

### Cards
Card name:
```txt
{task.title}
```

Card description template:
```md
## TaskForge Task
Task ID: task-auth-1
Sprint: Sprint 1 (sprint-1)

## Description
Implement authentication callback handling.

## Delivery Metadata
Assignee: Priya
Priority: high
Story Points: 5
Dependencies: task-auth-0, task-api-2

## Reasoning Summary
Assigned to Priya because the task aligns with backend API and authentication experience.
```

Rules:
- Omit optional sections only when the matching include option is false.
- If a value is missing, use readable fallbacks such as `Unassigned`, `Not specified`, or `None`.
- Keep card description deterministic and stable across repeated exports.
- Do not include raw prompts, raw transcript text, or hidden reasoning.
- Description should stay concise and avoid excessive Markdown tables.

### Labels
If `card_label_strategy = "priority"`, create or reuse board labels:
```txt
critical
high
medium
low
```

Rules:
- Label colors should use Trello-supported colors where available.
- If label creation fails, continue card creation without labels and emit a recoverable warning.
- Do not fail the whole export because priority labels fail.

### Card Positions
Cards should appear in workspace task order within each sprint list.

## Export Validation Rules

Validation must run before Trello resource creation.

Workspace readiness checks:
- Workspace exists.
- Workspace has a `plan`.
- `plan.project_name` or metadata fallback can produce a board name.
- Workspace has at least one sprint.
- At least one sprint has at least one task.
- Every sprint has a non-empty `sprint_id` and title fallback.
- Every task has a non-empty `task_id` and title.
- Task IDs are unique across the workspace.
- Dependency IDs either reference existing task IDs or are recorded as export warnings.
- Card description after formatting is not empty.
- Export item count is within safe Phase-2 limits.

Recommended limits:
```txt
max_sprints = 25
max_tasks = 500
max_card_description_chars = 12000
```

Credential checks:
- API key is non-empty.
- Token is non-empty.
- Credential validation call succeeds when `validate_credentials = true`.
- Credentials are rejected with `TRELLO_AUTH_FAILED` on 401 or 403.

Warning-level export checks:
- Unassigned tasks.
- Missing story points.
- Missing task descriptions.
- Missing reasoning summaries.
- Existing critical workspace warnings.
- Invalid dependency references that can be represented textually but not linked.

Rules:
- Critical structural failures block export.
- Warning-level issues should be shown in confirmation UI but should not block export unless the user selects a future strict mode.
- Validation result must be deterministic.

## Error Handling

Structured export error shape:
```json
{
  "code": "TRELLO_CARD_CREATE_FAILED",
  "message": "Failed to create Trello card after retry.",
  "target": {
    "task_id": "task-auth-1",
    "sprint_id": "sprint-1"
  },
  "recoverable": true
}
```

Error codes:
```txt
WORKSPACE_NOT_FOUND
WORKSPACE_CORRUPTED
WORKSPACE_EXPORT_VALIDATION_FAILED
EXPORT_PROVIDER_UNSUPPORTED
EXPORT_MODE_UNSUPPORTED
EXPORT_ALREADY_RUNNING
EXPORT_REQUEST_INVALID
TRELLO_AUTH_FAILED
TRELLO_RATE_LIMITED
TRELLO_BOARD_CREATE_FAILED
TRELLO_LIST_CREATE_FAILED
TRELLO_CARD_CREATE_FAILED
TRELLO_LABEL_CREATE_FAILED
TRELLO_NETWORK_ERROR
EXPORT_PARTIAL_FAILURE
EXPORT_HISTORY_PERSISTENCE_FAILED
EXPORT_CANCELLED
EXPORT_INTERNAL_ERROR
```

Rules:
- Workspace validation failure must occur before Trello calls.
- Credential failure must occur before board creation.
- Board creation failure fails the export.
- List creation failure fails the affected sprint; with `continue_cards`, tasks in that sprint cannot export and should be marked failed.
- Card creation failure should retry and then either continue or fail fast based on `failure_policy`.
- History persistence failure should not delete Trello resources; return success or partial success with a metadata warning that history persistence failed.
- Never return raw Trello response bodies directly to the frontend.

## Retry And Failure Recovery

Retryable conditions:
- HTTP 429 rate limit.
- HTTP 408 timeout.
- HTTP 500, 502, 503, 504.
- transient network errors.

Retry policy:
```txt
max_attempts = 3
base_delay_seconds = 0.5
backoff = exponential
jitter = small deterministic or bounded random jitter
```

Rules:
- Do not retry 400 validation errors.
- Do not retry 401 or 403 credential failures.
- Respect Trello rate limit headers if present.
- Emit progress events before and after retry attempts without exposing credentials.
- Mark failed card/list items with target IDs for recoverability.

Recovery behavior:
- If board creation succeeds and later cards fail, return board URL and partial result.
- Do not attempt automatic deletion of the board on partial failure.
- Export history must record partial success with failed task IDs.
- Retrying the export later should create a new board in first slice unless idempotency support is fully implemented.

Idempotency:
- Accept an optional `idempotency_key`.
- Use it to prevent duplicate concurrent export attempts within the same backend process if feasible.
- Persisted idempotency is not required in the first slice.
- Do not promise exact Trello deduplication unless implemented and tested.

Cancellation:
- Client-side disconnect should stop streaming where possible.
- Already-created Trello resources should remain.
- Emit or record `cancelled` only if cancellation is detected before terminal completion.
- Do not store credentials after cancellation.

## Backend Architecture

The export system must be built around a repository-style provider boundary. In this spec, "repository" means a plug-in adapter that persists or publishes a provider-neutral project board plan into an external project-management system. The orchestration layer must treat Trello, Jira, GitHub Projects, Linear, or future tools as interchangeable repositories.

Core dependency rule:
```txt
FastAPI route -> ExportPipeline -> ExportRepository interface -> Provider adapter -> External API
```

Forbidden dependency:
```txt
FastAPI route or ExportPipeline -> Trello client directly
```

Provider-neutral layers:
- workspace export validation,
- workspace-to-export-plan mapping,
- export status models,
- export history models,
- retry policy contracts,
- SSE event builders,
- frontend workflow state.

Provider-specific layers:
- credential schema,
- external HTTP client,
- external DTO mapping,
- provider capability declarations,
- provider-specific limits,
- provider-specific error translation.

Recommended new files:
```txt
models/export/
models/api/export.py
repositories/export/base.py
repositories/export/registry.py
repositories/export/trello_repository.py
services/export/base.py
services/export/validation.py
services/export/mapper.py
services/export/history.py
services/export/status_store.py
integrations/trello/client.py
integrations/trello/models.py
integrations/trello/errors.py
app/orchestration/export_pipeline.py
app/api/export.py
app/streaming/export_events.py
tests/export/
tests/integrations/test_trello_client.py
tests/orchestration/test_export_pipeline.py
```

### `repositories/export/base.py`
- Define the provider-agnostic `ExportRepository` protocol.
- Keep all orchestration-facing methods provider-neutral.
- Accept provider-neutral export plans, credentials, options, and progress callbacks.
- Return provider-neutral export results.
- Do not expose Trello board/list/card DTOs to the pipeline.

Required interface shape:
```python
class ExportRepository(Protocol):
    provider: ExportProvider

    def capabilities(self) -> ExportProviderCapabilities:
        ...

    async def validate_credentials(
        self,
        credentials: ExportCredentials,
    ) -> ExportCredentialValidationResult:
        ...

    async def export_board(
        self,
        plan: ExportBoardPlan,
        credentials: ExportCredentials,
        options: ExportOptions,
        event_sink: ExportEventSink | None = None,
    ) -> ExportResult:
        ...
```

Rules:
- `ExportBoardPlan`, `ExportListPlan`, and `ExportCardPlan` are provider-neutral.
- `ExportCredentials` may be a discriminated union internally, but the pipeline must pass it through the interface rather than inspect Trello fields.
- Provider adapters own provider-specific credential validation and external API calls.
- Adding Jira later should mean adding `JiraExportRepository`, Jira models/client, registry entry, and frontend provider labels/options if exposed.

### `repositories/export/registry.py`
- Provide `ExportRepositoryRegistry`.
- Register available export repositories by provider name.
- Resolve repositories with `get(provider)`.
- Return `EXPORT_PROVIDER_UNSUPPORTED` for unregistered providers.
- Avoid hardcoded Trello imports in routes except through registry construction.

Example:
```python
registry = ExportRepositoryRegistry()
registry.register(TrelloExportRepository(trello_client))
repository = registry.get(request.provider)
```

### `repositories/export/trello_repository.py`
- Implement `ExportRepository`.
- Translate `ExportBoardPlan` into Trello board/list/card API calls.
- Translate provider-neutral card metadata into Trello card descriptions and labels.
- Use `integrations/trello/client.py` for HTTP only.
- Convert Trello-specific errors into provider-neutral `ExportError` values.
- Keep all Trello DTOs inside this repository or `integrations/trello`.

### `services/export/base.py`
- Define provider-neutral export plan models and helper contracts used by repositories.
- Define `ExportProviderCapabilities`.
- Define `ExportEventSink`.
- Keep Trello out of base service definitions.

### `services/export/validation.py`
- Validate workspace export readiness.
- Produce blocking errors and non-blocking warnings.
- Calculate export preview counts.
- Remain independently testable and deterministic.

### `services/export/mapper.py`
- Convert `WorkspaceStateSchema` into provider-neutral `ExportBoardPlan`.
- Convert sprints into `ExportListPlan` records.
- Convert tasks into `ExportCardPlan` records.
- Format Trello card descriptions through deterministic templates.
- Enforce description length limits.

### `services/export/history.py`
- Build safe `ExportHistoryRecord` objects.
- Append export records to workspace metadata.
- Never accept credentials as input.
- Keep history serialization compatible with SQLite workspace persistence.

### `services/export/status_store.py`
- Track in-process export status for currently running exports.
- Prevent duplicate concurrent exports for the same workspace when possible.
- Keep implementation lightweight; no Redis or background queue.

### `integrations/trello/client.py`
- Own direct Trello HTTP calls.
- Accept `TrelloCredentials`.
- Expose methods:
  - `validate_credentials()`
  - `create_board()`
  - `create_list()`
  - `create_or_get_label()`
  - `create_card()`
- Convert Trello HTTP failures into typed integration errors.
- Avoid logging request URLs with credential query params.

### `app/orchestration/export_pipeline.py`
- Own the full export workflow.
- Load workspace through existing repository boundary.
- Validate workspace.
- Build export plan.
- Resolve the target `ExportRepository` from the provider registry.
- Validate provider credentials through the resolved repository.
- Execute export through the resolved repository.
- Append export history to workspace metadata.
- Persist updated workspace.
- Publish SSE events when an event sink is provided.
- Return structured response for non-streaming route.
- Never import `TrelloExportRepository`, `TrelloClient`, or Trello DTOs directly.

### `app/api/export.py`
- Keep routes thin.
- Construct pipeline using existing SQLite workspace repository.
- Construct or inject the export repository registry.
- Provide non-streaming, streaming, validate, and history routes.
- Use existing response envelope style.
- Do not perform Trello HTTP calls directly in route functions.

### `app/streaming/export_events.py`
- Provide export-specific event builders.
- Reuse existing SSE encoder/publisher patterns.
- Keep event payloads secret-safe.

## Trello Integration Details

Recommended Trello endpoints:
```txt
GET /1/members/me
POST /1/boards/
POST /1/lists
POST /1/cards
POST /1/labels
```

Credential handling:
- Trello API commonly uses `key` and `token` parameters.
- Ensure logs never include full URLs containing `key` or `token`.
- Prefer HTTP client parameter redaction in logging helpers.

HTTP client:
- Use `httpx` if already available; otherwise use the smallest dependency-compatible client in the repo.
- Timeouts should be explicit.
- Client should be injectable for tests.

Timeout defaults:
```txt
connect_timeout_seconds = 5
read_timeout_seconds = 20
write_timeout_seconds = 20
```

## Security Considerations

Credential rules:
- Trello API key and token are submitted per export request.
- Backend uses credentials only for the current request.
- Credentials are not persisted in SQLite, JSON storage, logs, progress events, export history, or exceptions.
- Frontend stores credentials only in modal component state.
- Clearing, closing, success, failure, and cancellation states must clear credential input values.
- Browser localStorage/sessionStorage must not store credentials.

Transport:
- Local development may use localhost HTTP.
- Production must document HTTPS requirement before enabling external credential entry.

Logging:
- Log export IDs, workspace IDs, provider, stage, counts, and sanitized error codes.
- Do not log:
  - API keys,
  - tokens,
  - Authorization headers,
  - full Trello URLs with query params,
  - raw Trello error bodies,
  - full card descriptions if they contain sensitive planning data.

Frontend safety:
- Credential fields should use password input type.
- Include a short inline note that credentials are used for this export request and are not saved.
- Avoid displaying credentials back to the user after submission.
- Disable browser autocomplete where practical:
```txt
autoComplete="off"
```

## Workspace Metadata Updates

Implementation should extend workspace metadata additively:
```python
class WorkspaceMetadataSchema(BaseModel):
    workspace_id: str
    workspace_name: str | None = None
    owner: str | None = None
    created_at: str | None = None
    updated_at: str | None = None
    clarification: dict[str, Any] | None = None
    exports: list[ExportHistoryRecord] = Field(default_factory=list)
```

Rules:
- Regenerate TypeScript workspace metadata types after schema changes.
- Older persisted workspaces without `exports` must hydrate with an empty list.
- Export history append should update `metadata.updated_at` and `status.last_updated`.
- Export must not alter sprint/task content.
- Export history should remain available through `GET /api/workspace/{workspace_id}` and `GET /api/workspace/{workspace_id}/exports`.

## Audit And History Tracking

Audit-safe events to record:
- export requested,
- validation passed/failed,
- Trello credentials validated,
- board created,
- list creation counts,
- card creation counts,
- partial failures,
- export completed/failed/cancelled,
- metadata persistence success/failure.

Persistence:
- Store one export history record per completed, failed-after-resource-creation, partial, or cancelled export.
- For validation failures before external resources are created, history persistence is optional; if stored, mark `status = validation_failed`.
- Do not append to `operations_history`; export history belongs in metadata.

History display fields:
- provider,
- status,
- board name,
- board URL,
- started/completed timestamps,
- sprint/list count,
- card success/failure count.

## Frontend Workflow

### Entry Points
Primary entry point:
```txt
Top Navigation -> Export -> Trello
```

Secondary entry point:
```txt
Workspace action area near Generate / New Plan controls
```

Rules:
- Export action is disabled until a workspace is loaded.
- Export action is disabled while generation, edit, repair, or another export is in progress.
- If workspace has critical warnings, show a confirmation warning but do not block unless backend validation blocks.

### Trello Configuration Modal

Recommended files:
```txt
ui/react-app/src/components/export/TrelloExportModal.tsx
ui/react-app/src/components/export/TrelloCredentialStep.tsx
ui/react-app/src/components/export/TrelloExportPreview.tsx
ui/react-app/src/components/export/TrelloExportProgress.tsx
ui/react-app/src/components/export/TrelloExportResult.tsx
ui/react-app/src/components/export/ExportHistoryPanel.tsx
ui/react-app/src/hooks/useTrelloExport.ts
ui/react-app/src/hooks/useExportHistory.ts
ui/react-app/src/services/exportApi.ts
ui/react-app/src/types/export.ts
```

Modal steps:
```txt
credentials -> validate/preview -> confirm -> progress -> result
```

### Credential Step
Fields:
- Trello API Key
- Trello Token
- optional Board Name

Validation:
- API key required.
- Token required.
- Board name max 128 characters.
- Trim whitespace.
- Show validation inline.

UX copy:
```txt
Credentials are used for this export request only and are not saved.
```

Controls:
- Validate
- Cancel

### Preview And Confirmation
Show:
- Board name.
- Number of sprint lists.
- Number of task cards.
- Warning count.
- Critical validation blockers if any.
- Included metadata toggles:
  - assignee,
  - priority,
  - story points,
  - dependencies,
  - reasoning summary.

Rules:
- Toggles only change export options; they do not mutate workspace.
- Confirmation button starts SSE export.
- If validation fails, export button stays disabled.
- If validation returns warnings, user may still continue.

### Progress UI
Show an SSE-driven workflow timeline:
```txt
Validating workspace
Validating Trello credentials
Creating board
Creating sprint lists
Creating task cards
Saving export history
Complete
```

Progress details:
- Percent complete.
- Current sprint/list.
- Cards created count.
- Failed cards count.
- Latest safe message.

Rules:
- Avoid blocking spinner-only UI.
- Keep progress compact and operational.
- Do not hide the workspace canvas behind a full-screen page.
- Modal may remain open while progress streams.

### Success State
Show:
- Board name.
- Open in Trello button.
- Cards created count.
- Export timestamp.
- Done button.

Behavior:
- Clear credential fields.
- Refresh workspace metadata or export history from backend response if provided.
- Keep current workspace loaded.

### Partial Success State
Show:
- Board URL.
- Cards created and failed count.
- Failed task IDs/titles where available.
- Retry guidance.

Rules:
- Do not imply rollback occurred.
- Offer "View Trello board" when board exists.
- A future retry may create a new board unless exact idempotency is implemented.

### Failure State
Show:
- Clear error title.
- Recoverable message.
- Stage where failure occurred.
- Retry button when safe.

Examples:
```txt
Trello rejected the provided credentials.
Trello rate-limited the export. Wait a moment and retry.
Workspace export validation failed because no task cards were available.
```

Behavior:
- Preserve board name and non-secret options.
- Clear credential fields after terminal failure unless retry keeps modal open and user explicitly resubmits credentials.
- Workspace state remains unchanged except optional safe export failure history.

### Export History Display
Placement:
```txt
Right sidebar near evaluation/warnings, or a compact dropdown under Export
```

Show:
- Last export status.
- Provider icon/name.
- Board link if available.
- Counts.
- Timestamp.

Rules:
- Keep it compact.
- Do not render a generic integration table.
- History should feel like delivery handoff traceability.

## Frontend API Types

```ts
export type ExportProvider = 'trello'

export type ExportMode =
  | 'CREATE_NEW_BOARD'
  | 'APPEND_TO_EXISTING_BOARD'
  | 'DRY_RUN'

export type ExportStatus =
  | 'pending'
  | 'validating'
  | 'in_progress'
  | 'completed'
  | 'partial_success'
  | 'failed'
  | 'cancelled'
  | 'validation_failed'

export interface TrelloCredentialsInput {
  api_key: string
  token: string
}

export interface TrelloExportOptions {
  board_name?: string
  include_reasoning_summary: boolean
  include_dependencies: boolean
  include_story_points: boolean
  include_priority: boolean
  include_assignee: boolean
  card_label_strategy: 'none' | 'priority'
  failure_policy: 'fail_fast' | 'continue_cards'
  idempotency_key?: string
}

export interface TrelloExportRequest {
  provider: 'trello'
  mode: ExportMode
  credentials: TrelloCredentialsInput
  options: TrelloExportOptions
}

export interface ExportHistoryRecord {
  export_id: string
  provider: ExportProvider
  status: ExportStatus
  mode: ExportMode
  started_at: string
  completed_at: string | null
  board?: {
    id: string
    name: string
    url: string
  }
  summary: {
    sprints_total?: number
    sprints_exported?: number
    tasks_total?: number
    cards_created: number
    cards_failed: number
  }
  errors: ExportError[]
}
```

Frontend rules:
- Validate unknown API and SSE payloads at the service boundary.
- Keep credentials in local component state only.
- `WorkspaceContext` should update only from backend workspace or history responses.
- Do not call Trello directly from React.

## UI Design Requirements

The export experience should match the Phase-2 dark technical workspace:
- dark-only surfaces using existing CSS variables,
- compact modal layout,
- Lucide icons for key actions,
- progressive workflow states,
- professional operational language,
- no marketing-style integration splash screen,
- no generic SaaS marketplace layout.

Recommended visual language:
- board/list/card creation as a deployment handoff timeline,
- small status chips for validation, Trello, board, lists, cards, history,
- subtle success/warning/error indicators,
- Trello board link as a final action button.

Accessibility:
- Modal focus trap.
- Labels for credential fields.
- Keyboard-accessible toggles and buttons.
- Progress announcements should not be noisy.
- Do not rely only on color for failure/success.

## Implementation Plan

### Step 1: Backend Export Contracts
- Add provider-agnostic export models and repository interfaces.
- Add Trello-specific credential/options models.
- Add export response, error, item, and history models.
- Add model validation tests.

### Step 2: Export Repository Registry
- Add `ExportRepository` protocol.
- Add provider capabilities model.
- Add repository registry/factory.
- Add unsupported provider handling.
- Add tests proving the pipeline can resolve Trello through the registry without importing Trello directly.

### Step 3: Workspace Metadata Extension
- Add `exports` to workspace metadata schema.
- Ensure older workspaces hydrate with `exports = []`.
- Regenerate TypeScript types if the project uses generated types for workspace metadata.
- Add persistence compatibility tests.

### Step 4: Export Validation
- Implement deterministic workspace export validator.
- Add preview count calculation.
- Add blocking and warning-level checks.
- Add tests for empty workspace, missing tasks, duplicate task IDs, invalid dependencies, and valid workspace.

### Step 5: Export Mapper
- Map WorkspaceState to provider-neutral board/list/card plan.
- Implement deterministic Trello card Markdown description formatting.
- Add tests proving all required card metadata is included.

### Step 6: Trello Client
- Implement injectable Trello HTTP client.
- Add credential validation, board creation, list creation, label creation, and card creation methods.
- Add typed Trello errors and redacted logging.
- Add tests with mocked HTTP responses for success, auth failure, rate limit, retryable errors, and non-retryable errors.

### Step 7: Trello Export Repository
- Implement the provider-agnostic `ExportRepository` interface for Trello.
- Execute the mapped export plan through the Trello client.
- Apply retry policy.
- Support `fail_fast` and `continue_cards`.
- Emit safe progress callbacks.
- Aggregate partial failures.
- Add repository tests for complete, partial, fail-fast, label failure, retry behavior, and provider-neutral result shape.

### Step 8: Export Pipeline
- Load workspace.
- Validate workspace.
- Resolve provider repository.
- Validate credentials through repository.
- Build export plan.
- Execute export through repository.
- Append export history.
- Persist metadata update.
- Return structured result.
- Add orchestration tests for success, validation failure, auth failure, board failure, partial card failures, history persistence failure, and missing workspace.

### Step 9: SSE Export Route
- Add `POST /api/workspace/{workspace_id}/export/trello/stream`.
- Add export event builders.
- Reuse existing SSE encoder/publisher patterns.
- Add streaming route tests where FastAPI dependencies are available.

### Step 10: Non-Streaming And Support Routes
- Add `POST /api/workspace/{workspace_id}/export/trello`.
- Add `POST /api/workspace/{workspace_id}/export/trello/validate`.
- Add `GET /api/workspace/{workspace_id}/exports`.
- Register routes in `app/main.py`.
- Update `docs/api-contracts.md`.

### Step 11: Frontend Services And Hooks
- Add typed export service methods.
- Add fetch-based POST SSE consumption for export events.
- Add `useTrelloExport`.
- Add `useExportHistory`.
- Add response guards for malformed payloads.

### Step 12: Frontend Modal Workflow
- Add Trello export modal.
- Add credential step.
- Add validation/preview step.
- Add confirmation step.
- Add progress timeline step.
- Add success, partial success, and failure result states.
- Clear credential state on close and terminal states.

### Step 13: Export Entry Points And History
- Add Export/Trello action in top navigation.
- Add compact export history display.
- Disable export during conflicting workspace operations.
- Keep sprint canvas visible and unchanged.

### Step 14: Verification
- Run focused backend tests for export, workspace, streaming, and orchestration.
- Run full backend pytest if unrelated existing failures are resolved; otherwise document pre-existing failures.
- Run frontend production build.
- Run lint and document any unchanged generated shadcn warnings.
- Manually verify successful export, invalid credentials, empty workspace validation failure, partial card failure, and history display.

### Step 15: Documentation
- Update `docs/api-contracts.md`.
- Update `context/phase-2/progress-tracker.md`.
- Update `architecture.md` only if export boundaries or metadata shape change beyond this spec.

## Testing Strategy

### Backend Unit Tests
- Export request models redact credentials.
- Export repository interface is provider-neutral and contains no Trello DTOs.
- Export repository registry resolves Trello by provider name.
- Export repository registry returns structured unsupported provider errors.
- Export pipeline uses the repository interface rather than importing Trello client or Trello repository directly.
- Export options validate board name length.
- Workspace export validator blocks empty plans.
- Workspace export validator detects duplicate task IDs.
- Workspace export validator warns on invalid dependency references.
- Export mapper creates one list per sprint.
- Export mapper creates one card per task.
- Card descriptions include title, description, assignee, priority, story points, dependencies, sprint information, and reasoning summary.
- Card descriptions use fallbacks for missing assignee or metadata.
- Trello client redacts credentials from errors/loggable values.
- Trello client maps auth failures to `TRELLO_AUTH_FAILED`.
- Trello client retries 429 and 5xx failures.
- Trello client does not retry 400 or 401/403 failures.
- Trello export repository handles label creation failure as recoverable.
- Trello export repository handles partial card failures with `continue_cards`.
- Trello export repository stops on first card failure with `fail_fast`.
- Export pipeline persists export history on success.
- Export pipeline records partial success history.
- Export pipeline does not persist credentials.
- Export pipeline preserves workspace plan content.
- Export pipeline returns structured errors for missing/corrupted workspace.

### Backend Route And Streaming Tests
- Validate route returns preview and no Trello resources are created.
- Non-streaming export route returns standard response envelope.
- Streaming route emits started, validation, board, list, card, progress, history, and terminal events.
- Streaming route emits failed terminal event on credential failure.
- SSE events have increasing sequence numbers.
- SSE events do not contain credentials.

### Frontend Tests
- Export button disabled without workspace.
- Trello modal validates required credentials.
- Credentials are not stored in localStorage/sessionStorage.
- Validation preview renders board/list/card counts.
- Confirmation starts SSE export.
- Progress timeline updates from SSE events.
- Success state shows Trello board link.
- Partial success state shows failed task count.
- Failure state shows actionable sanitized errors.
- Closing modal clears credential inputs.
- Export history renders from workspace metadata or history endpoint.
- Frontend does not mutate sprint/task state during export.
- Production build passes.

### Manual Verification
1. Generate or hydrate a workspace with multiple sprints and tasks.
2. Open Trello export from the top navigation.
3. Enter Trello API key and token.
4. Validate credentials and preview export counts.
5. Confirm export.
6. Watch SSE progress through validation, board creation, list creation, card creation, and history update.
7. Open the Trello board and confirm sprint lists exist.
8. Open task cards and confirm metadata sections are present.
9. Reload the workspace and confirm export history persists without credentials.
10. Try invalid credentials and confirm no board is created.
11. Simulate a card failure and confirm partial success is visible.

## Acceptance Criteria
1. Users can export a persisted `WorkspaceState` to Trello with runtime-provided API key and token.
2. Backend creates a Trello board, sprint lists, and task cards from workspace data.
3. Every Trello card includes task title, description, assignee, priority, story points, dependencies, sprint information, and concise reasoning summary.
4. Workspace export validation runs before Trello resource creation.
5. Trello credential validation runs before board creation.
6. Export progress streams through SSE with safe event payloads.
7. Success, partial success, failure, and validation failure states are represented with structured responses.
8. Export history is appended to workspace metadata without credentials.
9. Frontend credentials remain modal-local and are cleared after terminal states or close.
10. Frontend updates only from backend responses and never calls Trello directly.
11. Export does not mutate sprint/task plan content.
12. The export architecture supports future providers through a repository-style plug-in interface and provider registry.
13. Trello-specific HTTP, DTO, credential, and error handling is isolated inside the Trello repository/integration layer.
14. Adding Jira or another PM tool should require a new provider repository plus registration, with no or minimal changes to export validation, mapping, orchestration, SSE envelope, and frontend progress state.
15. Existing workspace generation, hydration, edit, repair, and employee workflows remain backward compatible.
16. `docs/api-contracts.md` and `context/phase-2/progress-tracker.md` are updated during implementation.

## Risks

Risk: Trello credentials leak through logs or SSE events.

Mitigation:
```txt
Use secret-safe models, redact integration logs, sanitize exceptions, and add tests asserting event payloads and history records do not contain credential values.
```

Risk: Partial Trello failures leave users unsure what exists.

Mitigation:
```txt
Return board URL, item-level success/failure counts, failed task IDs, and clear partial-success messaging. Do not imply rollback.
```

Risk: Export logic becomes Trello-specific and blocks future providers.

Mitigation:
```txt
Force all external PM tools behind the `ExportRepository` interface and registry. The pipeline consumes only provider-neutral export plans/results and never imports Trello-specific clients or DTOs.
```

Risk: Frontend becomes a generic integration setup page.

Mitigation:
```txt
Keep export inside the planning workspace as a delivery handoff workflow with preview, progress, and history tied to the current plan.
```

Risk: Repeated retries create duplicate cards.

Mitigation:
```txt
Retry only failed HTTP calls before a success response is accepted, expose idempotency as best-effort in the first slice, and avoid promising Trello-level deduplication until it is implemented.
```

## Definition Of Done
The Trello Export System is complete when a user can load a persisted TaskForge AI workspace, provide Trello credentials for a single request, validate and confirm the export, watch SSE-driven progress while TaskForge creates the Trello board, sprint lists, and metadata-rich task cards, then see a safe export history record attached to the workspace without any credential persistence, frontend-only orchestration, or mutation of the source sprint plan.
