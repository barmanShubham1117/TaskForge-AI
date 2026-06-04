# Feature Spec 17: Workspace Listing and Frontend Get Workspace Integration

## Status
- Implemented

## Goal
Expose a lightweight workspace listing API and integrate it into the frontend so users can see persisted planning workspaces, select one from the workspace sidebar, and hydrate the full workspace through the existing `GET /api/workspace/{workspace_id}` API.

## User Value
- Users can return to prior generated sprint plans without manually tracking workspace IDs.
- The main workspace remains backed by the persisted `WorkspaceState` object.
- The frontend can render a fast list of saved workspaces without loading every full workspace payload.

## Scope

### Backend
- Add a minimal workspace summary contract.
- Extend the workspace repository boundary with a read-only listing method.
- Implement SQLite-backed listing from the existing `workspaces` table.
- Add a retrieval service method for listing summaries.
- Add `GET /api/workspaces` under the existing planning API router.
- Preserve `GET /api/workspace/{workspace_id}` as the full hydration endpoint.

### Frontend
- Add typed API contracts for workspace summaries.
- Add a workspace list API client.
- Add a focused hook for loading workspace summaries and selecting a workspace.
- Replace the left-sidebar placeholder with persisted workspace shortcuts.
- Selecting a workspace must call `GET /api/workspace/{workspace_id}` and set the returned workspace in `WorkspaceContext`.

## Non-Goals
- No workspace deletion, rename, search, pagination UI, multi-user filtering, or authentication.
- No frontend orchestration logic.
- No changes to sprint generation, evaluation, validation, repair, or SSE behavior.
- No loading of every full workspace just to render the list.

## Backend Contract

### Route
`GET /api/workspaces`

### Success Response
```json
{
  "workspaces": [
    {
      "workspace_id": "workspace-abc",
      "workspace_name": "Checkout Modernization",
      "project_name": "Checkout Modernization",
      "created_at": "2026-06-04T10:00:00Z",
      "updated_at": "2026-06-04T10:05:00Z",
      "status_phase": "complete",
      "sprint_count": 2,
      "task_count": 14,
      "warning_count": 1
    }
  ],
  "total": 1
}
```

### Error Response
- Persistence-level read failures return HTTP `500`.
- Response body:
```json
{
  "error": "WorkspaceListFailed",
  "message": "Workspace summaries could not be loaded.",
  "code": "WORKSPACE_LIST_FAILED"
}
```

## Workspace Summary Fields
- `workspace_id`: persisted workspace identifier.
- `workspace_name`: optional metadata name.
- `project_name`: plan project name used as the primary display label.
- `created_at`: metadata timestamp if present, otherwise row creation timestamp.
- `updated_at`: metadata timestamp if present, otherwise row update timestamp.
- `status_phase`: current workspace status phase.
- `sprint_count`: number of persisted sprints.
- `task_count`: total tasks across all persisted sprints.
- `warning_count`: total persisted warnings.

## Backend Design
- Add `WorkspaceSummarySchema` in the workspace persistence schema module.
- Add `list(self) -> list[WorkspaceSummarySchema]` to `WorkspaceRepository`.
- SQLite listing should query `workspace_id`, `state_json`, `created_at`, and `updated_at`, ordered by `updated_at DESC`.
- SQLite listing should deserialize each `state_json` through existing workspace validation and derive summary fields from the validated state.
- If any row is invalid, listing fails with `WorkspacePersistenceError`. This keeps persistence corruption visible and consistent with full workspace retrieval.
- JSON storage can implement listing by loading local persisted workspace files and deriving summaries from validated states, preserving repository compatibility.

## Frontend Design
- Add `WorkspaceSummary` and `ListWorkspacesResponse` TypeScript interfaces.
- Add `listWorkspaces(signal?)` to `workspaceApi.ts`.
- Add `useWorkspaceList()` to load summaries, expose loading/error state, and refresh after workspace changes.
- Left sidebar renders:
  - current workspace card when loaded,
  - saved workspace shortcut list,
  - loading and error states,
  - a compact empty state when no persisted workspaces exist.
- Clicking a saved workspace:
  - calls `getWorkspace(workspace_id)`,
  - sets the returned workspace through `WorkspaceContext`,
  - persists the selected ID through existing context behavior.
- If the selected workspace cannot be loaded, show a recoverable sidebar error and leave the current workspace unchanged.

## UX Rules
- The sidebar remains compact and workspace-oriented.
- The list shows minimal metadata only: title, updated timestamp, sprint/task counts, and warning count.
- The selected workspace should be visually distinct.
- Do not add a landing page, modal, or full workspace browser.

## Tests

### Backend
- Repository lists zero workspaces.
- Repository lists multiple workspaces ordered by `updated_at DESC`.
- Summary counts are derived correctly.
- Retrieval service delegates listing to the repository.
- API route returns summaries and total count.
- API route maps persistence failure to `WORKSPACE_LIST_FAILED`.

### Frontend
- Production build passes.
- Type guards reject malformed list responses.
- Sidebar selection uses `GET /api/workspace/{workspace_id}` and hydrates `WorkspaceContext`.

## Acceptance Criteria
- `GET /api/workspaces` returns minimal persisted workspace summaries.
- `GET /api/workspace/{workspace_id}` remains the only frontend path for loading full workspace state by selection.
- The frontend sidebar lists saved workspaces and hydrates the chosen workspace.
- Existing generation, SSE, hydration, evaluation, and warning rendering remain functional.
- `context/phase-2/progress-tracker.md` is updated after implementation.
