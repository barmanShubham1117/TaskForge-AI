# Feature Spec 18: Conversational Sprint Editing

## Status
- Designed

## Goal
Enable users to modify an existing persisted sprint workspace through typed conversational instructions that are parsed into validated, deterministic workspace operations.

The first implementation must support localized editing only:
- move a task between sprints,
- change a task assignee,
- change task priority,
- split a task into smaller tasks,
- and record unsupported regeneration requests without executing regeneration.

## User Value
- Users can refine a generated plan without regenerating the whole workspace.
- Edits remain explainable because each instruction becomes a visible operation.
- Evaluation and warnings refresh after mutations so the user immediately sees planning impact.
- The system starts feeling like an interactive AI delivery planning copilot instead of a static generator.

## Dependencies
- Task 11: Planner Pipeline Orchestrator
- Task 13: Workspace Persistence Integration
- Task 15: Backend SSE Streaming
- Task 16: Frontend Generate Sprint Plan SSE Integration
- Task 17: Workspace Listing and Frontend Get Workspace Integration
- Existing deterministic Evaluation Layer
- Existing deterministic Validation Layer

## Non-Negotiable Constraints
1. WorkspaceState remains the single source of truth.
2. Conversational edits must resolve into structured operations before mutation.
3. No unrestricted natural-language plan rewriting.
4. No autonomous repair loop.
5. No full sprint regeneration in this first editing slice.
6. No voice editing in this task.
7. Frontend must not contain operation execution, evaluation, validation, assignment, repair, or orchestration logic.
8. All operation payloads must be validated before workspace mutation.
9. Operations history remains append-only.
10. Evaluation and warnings must be recalculated after successful edits.
11. Reasoning visibility must use summaries only, not raw chain-of-thought or prompts.
12. Existing generate-plan and workspace hydration APIs must remain backward compatible.

## Scope

### Backend
- Add structured operation request and response models.
- Add a deterministic conversational intent parser that maps text to operation proposals.
- Add an operation validator for supported operation payloads.
- Add an operation engine that mutates a loaded workspace state through controlled operations.
- Add an edit orchestration workflow that:
  - loads the persisted workspace,
  - parses the user instruction,
  - validates the operation,
  - applies the mutation,
  - reruns deterministic evaluation and validation,
  - appends operation history,
  - appends safe reasoning summary events,
  - persists the updated workspace,
  - and returns the updated workspace.
- Add `POST /api/workspace/{workspace_id}/edit`.
- Optionally add `POST /api/workspace/{workspace_id}/edit/stream` only if the non-streaming route is complete first and tests remain focused.

### Frontend
- Add typed edit API contracts and service method.
- Replace placeholder operation service contracts with real edit calls.
- Add a compact conversational edit composer in the left sidebar.
- Render parsed operation preview or result summaries without making the UI chatbot-centric.
- Update `WorkspaceContext` only from the backend returned `WorkspaceState`.
- Show edit loading, success, unsupported, and failure states.
- Keep sprint canvas visible as the primary editing surface.

## Explicit Non-Goals
- No voice-assisted editing.
- No drag-and-drop task mutation.
- No selective LLM sprint regeneration.
- No repair workflow execution beyond existing deterministic evaluation and validation refresh.
- No employee retrieval reranking during reassignment.
- No creating or deleting whole sprints.
- No editing sprint dates or goals in this first slice.
- No batch multi-operation execution.
- No undo/redo stack.
- No WebSockets.
- No frontend-only optimistic workspace mutation.
- No raw LLM output display.

## Supported Operations

### MOVE_TASK
Move an existing task from its current sprint to a target sprint.

Payload:
```json
{
  "task_id": "task-auth-1",
  "target_sprint_id": "sprint-2"
}
```

Rules:
- `task_id` must exist exactly once.
- `target_sprint_id` must exist.
- Moving within the same sprint is a no-op failure with an actionable message.
- Dependencies are not automatically changed.
- Evaluation and warnings refresh after the move.

### CHANGE_ASSIGNEE
Update the assignee on an existing task.

Payload:
```json
{
  "task_id": "task-auth-1",
  "assignee": "Priya"
}
```

Rules:
- `task_id` must exist.
- `assignee` may be a non-empty string or `null` for unassigned.
- This slice does not rerun employee retrieval.
- The task confidence score should be conservatively adjusted only if a deterministic rule already exists; otherwise preserve it and let validation warnings surface risk.

### CHANGE_PRIORITY
Update task priority.

Payload:
```json
{
  "task_id": "task-auth-1",
  "priority": "high"
}
```

Rules:
- Allowed values: `low`, `medium`, `high`, `critical`.
- Invalid values fail validation before mutation.

### SPLIT_TASK
Replace one task with two or more subtasks in the same sprint.

Payload:
```json
{
  "task_id": "task-auth-1",
  "subtasks": [
    {
      "title": "Build auth callback handler",
      "description": "Implement backend callback handling.",
      "story_points": 3
    },
    {
      "title": "Add auth UI states",
      "description": "Add loading, error, and success states.",
      "story_points": 2
    }
  ]
}
```

Rules:
- `task_id` must exist.
- At least two subtasks are required.
- Subtask titles must be non-empty.
- Subtask story points must be non-negative integers.
- New task IDs are deterministic and derived from the original task ID plus an index.
- Existing assignee, priority, confidence score, and dependency context are inherited unless explicitly provided and validated.
- The original task is removed only after all replacement tasks validate.

### REGENERATE_SPRINT
Recognize regeneration intent but do not execute it in this task.

Payload:
```json
{
  "sprint_id": "sprint-2",
  "reason": "Make the sprint backend-heavy"
}
```

Rules:
- Parser may classify this intent.
- API returns an unsupported-operation response with `code="OPERATION_DEFERRED"`.
- The workspace must not mutate.
- A reasoning summary may explain that selective regeneration is deferred to a later task.

## Conversational Intent Parsing

The first implementation should use a deterministic parser for common command patterns before any LLM-based fallback.

Supported examples:
```txt
Move "Auth callback handler" to Sprint 2
Move task-auth-1 to sprint-2
Assign task-auth-1 to Priya
Unassign task-auth-1
Set task-auth-1 priority to critical
Split task-auth-1 into "Backend callback" and "Frontend states"
Regenerate Sprint 2 with fewer frontend tasks
```

Parser output:
```json
{
  "operation_type": "MOVE_TASK",
  "payload": {
    "task_id": "task-auth-1",
    "target_sprint_id": "sprint-2"
  },
  "confidence": 0.92,
  "needs_confirmation": false,
  "message": "Move task-auth-1 to sprint-2."
}
```

Rules:
- Prefer exact IDs when present.
- If a title match is used, require a single unambiguous match.
- If multiple tasks or sprints match, return `needs_confirmation=true` and do not mutate.
- If intent is unsupported, return a structured unsupported response.
- LLM fallback is optional and must produce the same structured proposal contract if added later.

## Backend Contract

### Route
`POST /api/workspace/{workspace_id}/edit`

### Request
```json
{
  "instruction": "Move task-auth-1 to sprint-2"
}
```

### Success Response
```json
{
  "success": true,
  "workspace": {},
  "operation": {
    "operation_id": "op-20260604-001",
    "operation_type": "MOVE_TASK",
    "payload": {
      "task_id": "task-auth-1",
      "target_sprint_id": "sprint-2"
    },
    "timestamp": "2026-06-04T12:00:00Z"
  },
  "warnings": [],
  "errors": [],
  "metadata": {
    "operation_status": "applied",
    "evaluation_refreshed": true,
    "validation_refreshed": true
  }
}
```

### Needs Confirmation Response
```json
{
  "success": false,
  "workspace": null,
  "operation": null,
  "warnings": [],
  "errors": [
    {
      "code": "AMBIGUOUS_OPERATION",
      "message": "Multiple tasks matched that instruction."
    }
  ],
  "metadata": {
    "operation_status": "needs_confirmation",
    "candidates": []
  }
}
```

### Unsupported Response
```json
{
  "success": false,
  "workspace": null,
  "operation": null,
  "warnings": [],
  "errors": [
    {
      "code": "OPERATION_UNSUPPORTED",
      "message": "That edit is not supported yet."
    }
  ],
  "metadata": {
    "operation_status": "unsupported"
  }
}
```

### Deferred Regeneration Response
```json
{
  "success": false,
  "workspace": null,
  "operation": null,
  "warnings": [],
  "errors": [
    {
      "code": "OPERATION_DEFERRED",
      "message": "Selective sprint regeneration is deferred to the repair/regeneration workflow."
    }
  ],
  "metadata": {
    "operation_status": "deferred",
    "operation_type": "REGENERATE_SPRINT"
  }
}
```

## Backend Design

Recommended new files:
```txt
models/operations/editing.py
app/operations/intent_parser.py
app/operations/operation_validator.py
app/operations/operation_engine.py
app/orchestration/edit_pipeline.py
app/api/operations.py
tests/operations/
tests/orchestration/test_edit_pipeline.py
```

### `models/operations/editing.py`
- Define `OperationType` as a constrained enum.
- Define `OperationProposal`.
- Define operation payload models.
- Define `EditWorkspaceRequest`.
- Define `EditWorkspaceResponse`.
- Define structured edit errors.

### `app/operations/intent_parser.py`
- Convert user instruction plus current workspace into an `OperationProposal`.
- Start deterministic with ID and simple title matching.
- Return unsupported or ambiguous proposals without mutation.
- Keep parser independently testable.

### `app/operations/operation_validator.py`
- Validate operation type and payload against current workspace.
- Ensure referenced tasks and sprints exist.
- Enforce priority and split-task rules.
- Return structured validation errors.

### `app/operations/operation_engine.py`
- Apply one validated operation to an in-memory workspace schema.
- Keep mutation localized.
- Return a new or safely updated `WorkspaceStateSchema`.
- Append `OperationSchema` to `operations_history`.
- Append a concise `ReasoningEventSchema` summarizing the edit.

### `app/orchestration/edit_pipeline.py`
- Own the full edit workflow.
- Load workspace through existing repository/retrieval service boundary.
- Parse, validate, apply, evaluate, validate warnings, persist.
- Preserve existing workspace if parsing or validation fails.
- Map persistence failures to structured API errors.

### `app/api/operations.py`
- Keep the route thin.
- Construct the edit pipeline using the existing SQLite repository.
- Return predictable response contracts.
- Do not directly mutate workspaces inside the route.

## Evaluation And Warning Refresh

After a successful mutation:
- Rebuild evaluation inputs from the updated workspace using existing deterministic evaluation service.
- Re-run validation engine against updated plan/evaluation data.
- Replace `workspace.evaluation` and `workspace.warnings` with refreshed outputs.
- Append reasoning summary such as:
  - `Task moved`
  - `Assignment updated`
  - `Priority changed`
  - `Task split`

If evaluation or validation fails:
- Do not discard the edit automatically.
- Return updated workspace with fail-safe evaluation/warning outputs if existing services already support fail-safe behavior.
- Add an actionable warning or error only through existing structured contracts.

## Frontend Design

Recommended updated files:
```txt
ui/react-app/src/services/operationsApi.ts
ui/react-app/src/types/api.ts
ui/react-app/src/types/operations.ts
ui/react-app/src/hooks/useWorkspaceEdit.ts
ui/react-app/src/layouts/LeftSidebar.tsx
ui/react-app/src/components/workspace/ConversationThread.tsx
ui/react-app/src/context/WorkspaceContext.tsx
```

### UI Placement
- Conversational editing lives in the left sidebar below transcript/generation controls and workspace list.
- The sprint board remains the largest visible surface.
- Right sidebar continues showing reasoning, evaluation, and warnings.
- Do not create a full-screen chat page.

### Edit Composer Behavior
- Input placeholder should invite operational edits, not open-ended chat.
- Submit is disabled without a loaded workspace.
- Submit is disabled while generation or another edit is in progress.
- On success, replace current workspace from backend response.
- On ambiguous or unsupported instructions, show compact inline feedback.
- Preserve user instruction text after failure for revision.

### Operation Result Display
- Show recent operation summaries from `workspace.operations_history`.
- Show the latest edit reasoning summary in the reasoning timeline.
- Highlight changed task or sprint only if this can be done from backend operation metadata without frontend inference.

## Frontend API Contract

```ts
export interface EditWorkspaceRequest {
  instruction: string
}

export type OperationStatus =
  | 'applied'
  | 'needs_confirmation'
  | 'unsupported'
  | 'deferred'
  | 'failed'

export interface EditWorkspaceResponse {
  success: boolean
  workspace: WorkspaceState | null
  operation: Operation | null
  warnings: unknown[]
  errors: ApiErrorResponse[]
  metadata: {
    operation_status: OperationStatus
    operation_type?: string
    evaluation_refreshed?: boolean
    validation_refreshed?: boolean
    candidates?: unknown[]
  }
}
```

Rules:
- Validate unknown response data at the service boundary.
- `WorkspaceContext` must only call `setWorkspace` when `success === true` and `workspace` is valid.
- Do not optimistically move tasks on the frontend.

## Implementation Plan

### Step 1: Backend Operation Contracts
- Add operation models and response contracts.
- Add tests for model validation and unsupported status shapes.
- Keep existing `models/workspace/operation.py` compatible unless migration is explicitly needed.

### Step 2: Deterministic Intent Parser
- Implement ID-first parsing for move, assign, unassign, priority, split, and regenerate intents.
- Add title matching only when unambiguous.
- Add parser tests for supported, ambiguous, unsupported, and deferred instructions.

### Step 3: Operation Validator
- Validate task/sprint existence and payload rules.
- Add tests for each operation and failure mode.

### Step 4: Operation Engine
- Apply validated workspace mutations.
- Append operation history and reasoning event.
- Add tests proving unaffected sprints/tasks remain unchanged.

### Step 5: Edit Pipeline
- Load workspace, parse, validate, apply, refresh evaluation/warnings, persist, and return response.
- Add orchestration tests for success, ambiguous, unsupported, deferred, missing workspace, and persistence failure.

### Step 6: FastAPI Route
- Add `POST /api/workspace/{workspace_id}/edit`.
- Register router in `app/main.py`.
- Add focused route tests where FastAPI dependencies are available.
- Update `docs/api-contracts.md`.

### Step 7: Frontend Service And Hook
- Implement typed `editWorkspace` in `operationsApi.ts`.
- Add `useWorkspaceEdit`.
- Keep state transitions serializable and centralized.

### Step 8: Frontend UI
- Add compact edit composer and operation feedback in the left sidebar.
- Render operations history summaries.
- Use backend returned workspace for all visual updates.

### Step 9: Verification
- Run focused backend tests for operations, orchestration, workspace, evaluation, and validation.
- Run full backend pytest if validation expectation failures are resolved or document any pre-existing failures.
- Run frontend production build.
- Run lint and document existing generated shadcn warnings if unchanged.
- Manually verify move, assign, priority, split, unsupported, and deferred regeneration flows.

### Step 10: Documentation
- Update `docs/api-contracts.md`.
- Update `context/phase-2/progress-tracker.md`.
- Update architecture docs only if operation boundaries or workspace state structure change.

## Testing Strategy

### Backend
- Intent parser maps exact ID instructions correctly.
- Intent parser resolves unambiguous task title references.
- Intent parser returns ambiguity without mutation.
- Intent parser classifies unsupported instructions.
- Regeneration intent returns deferred status.
- Validator rejects missing tasks, missing sprints, invalid priorities, and invalid split payloads.
- Operation engine moves a task without losing task fields.
- Operation engine changes assignee.
- Operation engine changes priority.
- Operation engine splits a task deterministically.
- Operation history is append-only.
- Reasoning summary is appended and safe.
- Edit pipeline refreshes evaluation and warnings after success.
- Edit pipeline does not persist on parse or validation failure.
- API route returns structured success and error contracts.

### Frontend
- Production build passes.
- Edit API rejects malformed responses.
- Edit composer disables without workspace.
- Successful edit updates `WorkspaceContext` with backend workspace.
- Failed edit preserves current workspace.
- Unsupported and deferred instructions render concise feedback.
- No frontend-only sprint mutation occurs.

## Manual Verification
1. Generate or hydrate a workspace.
2. Submit `Move task-id to sprint-id`.
3. Confirm the task moves after backend response and warnings refresh.
4. Submit `Assign task-id to Name`.
5. Confirm assignee updates and operation history records the edit.
6. Submit `Set task-id priority to critical`.
7. Confirm priority updates.
8. Submit a split instruction.
9. Confirm replacement tasks appear in the same sprint with deterministic IDs.
10. Submit an ambiguous title-based instruction.
11. Confirm the workspace does not mutate.
12. Submit a regeneration instruction.
13. Confirm deferred response and no mutation.

## Acceptance Criteria
1. Users can submit conversational edit instructions against a persisted workspace.
2. Supported instructions resolve into structured operations.
3. Unsupported or ambiguous instructions do not mutate workspace state.
4. Successful operations mutate only the targeted workspace section.
5. Operation history is appended after every successful edit.
6. Safe reasoning summaries are appended after every successful edit.
7. Evaluation and warnings refresh after every successful edit.
8. Updated workspace is persisted and reloadable through `GET /api/workspace/{workspace_id}`.
9. Frontend updates only from backend returned `WorkspaceState`.
10. Sprint canvas remains the primary surface during editing.
11. No regeneration, repair execution, voice editing, or frontend-only mutation is introduced.
12. `docs/api-contracts.md` and `context/phase-2/progress-tracker.md` are updated.

## Risks

Risk: Natural language parsing becomes too broad and unreliable.

Mitigation:
```txt
Start with deterministic command patterns and return structured unsupported or ambiguous responses when confidence is low.
```

Risk: Reassignment appears more intelligent than it is because retrieval does not rerun.

Mitigation:
```txt
Make CHANGE_ASSIGNEE a direct user override and rely on validation warnings for risk visibility.
```

Risk: Split task mutation can accidentally lose dependency context.

Mitigation:
```txt
Validate all replacement tasks first, inherit core metadata intentionally, and test dependency preservation behavior explicitly.
```

Risk: Frontend accidentally duplicates operation execution logic.

Mitigation:
```txt
Keep React limited to instruction submission, loading states, and rendering the returned workspace.
```

## Definition Of Done
Conversational Sprint Editing is complete when a user can load a generated workspace, submit a concise natural-language edit, see it converted into a safe operation, receive the updated persisted workspace, and immediately inspect refreshed evaluation, warnings, reasoning summaries, and operation history without any uncontrolled regeneration or frontend-only mutation.
