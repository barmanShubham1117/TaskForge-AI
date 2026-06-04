# Feature Spec 19: Self-Healing Planning

## Status
- Implemented

## Goal
Add controlled self-healing workflows that detect repairable planning issues, propose deterministic repair actions, and apply localized fixes to a persisted workspace without uncontrolled regeneration or autonomous recursive behavior.

Self-healing must feel intelligent to the user while remaining predictable:
- warnings and evaluation thresholds identify repair candidates,
- repair suggestions explain what will change,
- the user can apply a repair intentionally,
- the backend performs all mutation,
- evaluation and warnings refresh after every successful repair,
- and the repair history remains visible in workspace state.

## User Value
- Users can correct low-quality plan sections without regenerating the whole workspace.
- The system turns warnings into actionable repair options.
- Planning confidence improves through visible, explainable repair workflows.
- Users retain control because repairs are localized and observable.
- The workspace starts behaving like an AI delivery planning copilot that can recover from common planning defects.

## Dependencies
- Task 8: Evaluation Layer
- Task 9: Validation Layer
- Task 11: Planner Pipeline Orchestrator
- Task 13: Workspace Persistence Integration
- Task 15: Backend SSE Streaming
- Task 16: Frontend Generate Sprint Plan SSE Integration
- Task 17: Workspace Listing and Frontend Get Workspace Integration
- Task 18: Conversational Sprint Editing, for edit-triggered repair refresh behavior
- Existing assignment ranking and deterministic assignment policy
- Existing workspace state schema with `repair_actions`

## Non-Negotiable Constraints
1. WorkspaceState remains the single source of truth.
2. Repair workflows must be threshold-triggered.
3. Repair workflows must be deterministic, localized, and observable.
4. No autonomous recursive repair loops.
5. No hidden repair execution.
6. No full workspace regeneration.
7. Selective regeneration is allowed only for explicitly scoped dependency or sprint sections and only after deterministic repair options fail or are unavailable.
8. Frontend must not contain repair, evaluation, validation, assignment, or orchestration logic.
9. Existing warnings and evaluation outputs must drive repair eligibility.
10. All repair payloads must be validated before mutation.
11. Repair history remains append-only.
12. Reasoning visibility must use safe summaries only, not raw chain-of-thought or prompts.
13. Existing generate-plan, workspace hydration, listing, and editing APIs must remain backward compatible.

## Scope

### Backend
- Add structured repair models for repair candidates, repair requests, repair results, and repair actions.
- Add a deterministic repair candidate detector that maps warnings and evaluation thresholds to possible repairs.
- Add repair validators for each supported repair action.
- Add repair engine functions for localized workspace mutation.
- Add a repair orchestration workflow that:
  - loads a persisted workspace,
  - refreshes evaluation and validation if required,
  - detects eligible repair candidates,
  - applies a requested repair when valid,
  - appends repair history,
  - appends safe reasoning summaries,
  - refreshes evaluation and warnings after mutation,
  - persists the updated workspace,
  - and returns the updated workspace plus repair metadata.
- Add `GET /api/workspace/{workspace_id}/repairs`.
- Add `POST /api/workspace/{workspace_id}/repair`.
- Optionally add `POST /api/workspace/{workspace_id}/repair/stream` after the non-streaming route is complete and tested.

### Frontend
- Add typed repair API contracts and service methods.
- Add a compact repair actions area in the right sidebar near warnings and evaluation.
- Show repair candidates as actionable, explainable items.
- Allow users to apply one repair at a time.
- Update `WorkspaceContext` only from the backend returned `WorkspaceState`.
- Show repair loading, success, unsupported, no-op, and failure states.
- Keep sprint canvas visible as the primary workspace surface.

## Explicit Non-Goals
- No autonomous repair loop.
- No scheduled background repair.
- No multi-repair batch execution in the first slice.
- No frontend-only optimistic mutation.
- No drag-and-drop repair behavior.
- No new vector database or external infrastructure.
- No graph RAG, hybrid retrieval, or expensive reranking pipeline.
- No LLM judge or recursive AI evaluator.
- No raw LLM reasoning display.
- No Trello export repair behavior.
- No voice-assisted repair commands in this task.
- No undo/redo stack.
- No WebSockets.

## Supported Repair Actions

### RERANK_ASSIGNMENT
Repair low-confidence or unassigned task assignments by reusing existing retrieval results when available, or by running the lightweight employee retrieval and deterministic assignment policy for only the affected task.

Trigger examples:
- `LOW_CONFIDENCE_ASSIGNMENT`
- `UNASSIGNED_TASK`
- assignment confidence below threshold

Payload:
```json
{
  "repair_type": "RERANK_ASSIGNMENT",
  "task_id": "task-auth-1"
}
```

Rules:
- `task_id` must exist exactly once.
- Candidate selection must use existing deterministic ranking and assignment policy.
- LLM tie-breaks remain gated by the existing assignment policy only when ambiguity genuinely remains.
- If no suitable candidate is found, preserve the task and return `REPAIR_NO_SAFE_CHANGE`.
- Refresh evaluation and warnings after a successful assignment update.

### REBALANCE_SPRINT
Repair sprint overload or workload imbalance by moving one or more low-dependency tasks to a less-loaded sprint.

Trigger examples:
- `SPRINT_OVERLOAD`
- poor `sprint_balance`
- workload distribution variance above threshold

Payload:
```json
{
  "repair_type": "REBALANCE_SPRINT",
  "source_sprint_id": "sprint-2",
  "target_sprint_id": "sprint-3",
  "task_ids": ["task-reporting-2"]
}
```

Rules:
- Source and target sprints must exist.
- Each task must exist in the source sprint.
- Tasks with unresolved dependencies should not move unless all related dependency references remain valid.
- The engine should prefer the smallest change that reduces overload.
- If no safe move exists, return `REPAIR_NO_SAFE_CHANGE`.

### REPAIR_DEPENDENCIES
Repair missing or invalid dependency references by removing invalid dependency IDs or reconnecting to an unambiguous matching task.

Trigger examples:
- `MISSING_DEPENDENCY`
- dependency completeness below threshold

Payload:
```json
{
  "repair_type": "REPAIR_DEPENDENCIES",
  "task_id": "task-checkout-3"
}
```

Rules:
- `task_id` must exist.
- Invalid dependency references may be removed when no target can be resolved.
- A dependency may be replaced only when there is a single deterministic title or ID match.
- The repair must not create dependency cycles.
- If ambiguity remains, return `REPAIR_NEEDS_CONFIRMATION`.

### ADD_QA_OWNERSHIP
Repair missing QA ownership by assigning an existing QA-capable employee to QA-heavy or validation-heavy tasks.

Trigger examples:
- `MISSING_QA_OWNERSHIP`

Payload:
```json
{
  "repair_type": "ADD_QA_OWNERSHIP",
  "task_id": "task-payment-tests"
}
```

Rules:
- The task must exist.
- The selected employee must have QA, test, validation, or automation profile evidence.
- If the current assignee is already QA-capable, the repair becomes a no-op with an explanatory result.
- If no QA-capable candidate exists, preserve the task and return `REPAIR_NO_SAFE_CHANGE`.

### MARK_REVIEW_REQUIRED
Convert a critical unresolved issue into an explicit review-required task annotation when no deterministic repair is safe.

Trigger examples:
- unresolved dependency ambiguity
- no safe assignment candidate
- severe confidence failure after attempted repair

Payload:
```json
{
  "repair_type": "MARK_REVIEW_REQUIRED",
  "task_id": "task-risk-1",
  "reason": "No deterministic dependency repair was available."
}
```

Rules:
- This does not pretend to fix the plan.
- It records that the issue needs human review.
- It may add a warning-safe metadata flag or reasoning summary, depending on current workspace schema compatibility.
- It must not suppress existing critical warnings unless the underlying issue is actually resolved.

## Deferred Repair Actions

### SELECTIVE_REGENERATE_SECTION
Recognize as a future capability, but do not implement in the first self-healing slice unless all deterministic repairs are already complete and tested.

Rules:
- Must target one sprint, task cluster, or dependency section only.
- Must validate structured LLM output before mutation.
- Must not rewrite unaffected sprints.
- Must be explicitly user-triggered.
- Must stream progress if implemented later.

## Repair Candidate Detection

The candidate detector maps workspace warnings and evaluation metrics into deterministic repair candidates.

Example mapping:
```txt
LOW_CONFIDENCE_ASSIGNMENT -> RERANK_ASSIGNMENT
UNASSIGNED_TASK -> RERANK_ASSIGNMENT
SPRINT_OVERLOAD -> REBALANCE_SPRINT
MISSING_DEPENDENCY -> REPAIR_DEPENDENCIES
MISSING_QA_OWNERSHIP -> ADD_QA_OWNERSHIP
No deterministic fix available -> MARK_REVIEW_REQUIRED
```

Candidate shape:
```json
{
  "repair_id": "repair-task-auth-1-assignment",
  "repair_type": "RERANK_ASSIGNMENT",
  "severity": "warning",
  "target": {
    "task_id": "task-auth-1",
    "sprint_id": "sprint-1"
  },
  "triggered_by": ["LOW_CONFIDENCE_ASSIGNMENT"],
  "title": "Improve assignment for Auth callback handler",
  "summary": "This task has low assignment confidence and can be reranked against employee profiles.",
  "estimated_impact": {
    "confidence_delta": 0.15,
    "warnings_may_resolve": ["LOW_CONFIDENCE_ASSIGNMENT"]
  },
  "requires_confirmation": false
}
```

Rules:
- Detection must not mutate workspace state.
- Detection must be independently callable.
- Detection should produce stable repair IDs for the same workspace state.
- Candidate summaries must be safe, concise, and user-facing.
- Candidate ranking should prioritize critical warnings, then confidence impact, then smallest repair surface.

## Backend Contract

### List Repair Candidates
`GET /api/workspace/{workspace_id}/repairs`

Success response:
```json
{
  "success": true,
  "workspace_id": "workspace-123",
  "repairs": [],
  "warnings": [],
  "errors": [],
  "metadata": {
    "evaluation_refreshed": false,
    "validation_refreshed": false,
    "repair_count": 0
  }
}
```

### Apply Repair
`POST /api/workspace/{workspace_id}/repair`

Request:
```json
{
  "repair_type": "RERANK_ASSIGNMENT",
  "target": {
    "task_id": "task-auth-1"
  },
  "repair_id": "repair-task-auth-1-assignment"
}
```

Success response:
```json
{
  "success": true,
  "workspace": {},
  "repair_action": {
    "repair_id": "repair-task-auth-1-assignment",
    "repair_type": "RERANK_ASSIGNMENT",
    "status": "applied",
    "target": {
      "task_id": "task-auth-1"
    },
    "summary": "Updated assignment for task-auth-1 using deterministic candidate ranking.",
    "timestamp": "2026-06-04T12:00:00Z"
  },
  "warnings": [],
  "errors": [],
  "metadata": {
    "evaluation_refreshed": true,
    "validation_refreshed": true,
    "warnings_resolved": ["LOW_CONFIDENCE_ASSIGNMENT"]
  }
}
```

No safe change response:
```json
{
  "success": false,
  "workspace": null,
  "repair_action": null,
  "warnings": [],
  "errors": [
    {
      "code": "REPAIR_NO_SAFE_CHANGE",
      "message": "No deterministic repair could safely improve this issue."
    }
  ],
  "metadata": {
    "repair_status": "no_safe_change"
  }
}
```

Needs confirmation response:
```json
{
  "success": false,
  "workspace": null,
  "repair_action": null,
  "warnings": [],
  "errors": [
    {
      "code": "REPAIR_NEEDS_CONFIRMATION",
      "message": "Multiple valid dependency targets were found."
    }
  ],
  "metadata": {
    "repair_status": "needs_confirmation",
    "candidates": []
  }
}
```

## Backend Design

Recommended new files:
```txt
models/repair.py
services/repair/candidate_detector.py
services/repair/repair_validator.py
services/repair/repair_engine.py
services/repair/assignment_repair.py
services/repair/sprint_rebalance.py
services/repair/dependency_repair.py
app/orchestration/repair_pipeline.py
app/api/repair.py
tests/repair/
tests/orchestration/test_repair_pipeline.py
```

### `models/repair.py`
- Define `RepairType`.
- Define `RepairTarget`.
- Define `RepairCandidate`.
- Define `RepairAction`.
- Define `ListRepairCandidatesResponse`.
- Define `ApplyRepairRequest`.
- Define `ApplyRepairResponse`.
- Define structured repair errors and statuses.

### `services/repair/candidate_detector.py`
- Accept current workspace, evaluation, and warnings.
- Produce deterministic repair candidates.
- Do not mutate workspace.
- Keep warning-to-repair mapping centralized and testable.

### `services/repair/repair_validator.py`
- Validate repair type and target payload.
- Ensure referenced tasks, sprints, and dependencies exist.
- Reject unsupported or unsafe repairs before mutation.

### `services/repair/repair_engine.py`
- Dispatch validated repairs to focused repair modules.
- Return updated workspace plus repair action metadata.
- Append repair history and safe reasoning summary.
- Keep mutation localized to affected tasks or sprints.

### `services/repair/assignment_repair.py`
- Reuse existing retrieval/ranking/assignment policy where possible.
- Reassign only the targeted task.
- Preserve task identity, dependencies, priority, and story points.

### `services/repair/sprint_rebalance.py`
- Select low-risk task movement candidates.
- Prefer moves that reduce overload with the fewest changed tasks.
- Avoid dependency-breaking moves.

### `services/repair/dependency_repair.py`
- Remove invalid dependency references when no safe match exists.
- Reconnect only to unambiguous deterministic matches.
- Prevent dependency cycles.

### `app/orchestration/repair_pipeline.py`
- Own repair candidate listing and repair application workflows.
- Load workspace through existing persistence boundaries.
- Refresh evaluation and validation when needed.
- Persist only after successful mutation.
- Return structured failures without mutating workspace.

### `app/api/repair.py`
- Keep routes thin.
- Construct the repair pipeline using existing repository boundaries.
- Return predictable response contracts.
- Do not directly execute repair logic in route handlers.

## Evaluation And Warning Refresh

After every successful repair:
- Rebuild evaluation input from the updated workspace.
- Run deterministic evaluation service.
- Run validation engine against the updated workspace and evaluation.
- Replace `workspace.evaluation` and `workspace.warnings` with refreshed outputs.
- Append a safe reasoning event summarizing the repair and result.
- Append a `RepairAction` to `workspace.repair_actions`.

If evaluation or validation fails:
- Preserve the applied workspace only if the underlying service has fail-safe behavior.
- Return fail-safe evaluation or warning outputs through existing contracts.
- Add a repair result summary that says the repair was applied but confidence refresh failed.

## Frontend Design

Recommended updated files:
```txt
ui/react-app/src/services/repairApi.ts
ui/react-app/src/types/repair.ts
ui/react-app/src/hooks/useRepairCandidates.ts
ui/react-app/src/hooks/useApplyRepair.ts
ui/react-app/src/layouts/RightSidebar.tsx
ui/react-app/src/panels/warnings/RepairActionsPanel.tsx
ui/react-app/src/context/WorkspaceContext.tsx
```

### UI Placement
- Repair candidates live in the right sidebar near warnings and evaluation.
- The panel should be compact, collapsible, and operational.
- Sprint canvas remains the main surface.
- Do not create a separate repair page.

### Repair Candidate UI
- Show repair type, target task or sprint, severity, short summary, and apply button.
- Use warning/error/info styling from existing CSS variables.
- Disable apply while generation, editing, or another repair is in progress.
- Avoid large explanatory text blocks.

### Apply Behavior
- On apply, call backend repair API.
- On success, replace current workspace from backend response.
- On failure, preserve the current workspace and show compact feedback.
- Refresh repair candidates after workspace update.
- Do not infer local mutations from repair metadata.

## Frontend API Contract

```ts
export type RepairType =
  | 'RERANK_ASSIGNMENT'
  | 'REBALANCE_SPRINT'
  | 'REPAIR_DEPENDENCIES'
  | 'ADD_QA_OWNERSHIP'
  | 'MARK_REVIEW_REQUIRED'

export type RepairStatus =
  | 'candidate'
  | 'applied'
  | 'no_safe_change'
  | 'needs_confirmation'
  | 'unsupported'
  | 'failed'

export interface RepairCandidate {
  repair_id: string
  repair_type: RepairType
  severity: 'info' | 'warning' | 'critical'
  target: Record<string, unknown>
  triggered_by: string[]
  title: string
  summary: string
  estimated_impact?: Record<string, unknown>
  requires_confirmation: boolean
}

export interface ApplyRepairRequest {
  repair_type: RepairType
  repair_id?: string
  target: Record<string, unknown>
}

export interface ApplyRepairResponse {
  success: boolean
  workspace: WorkspaceState | null
  repair_action: RepairAction | null
  warnings: unknown[]
  errors: ApiErrorResponse[]
  metadata: {
    repair_status?: RepairStatus
    evaluation_refreshed?: boolean
    validation_refreshed?: boolean
    warnings_resolved?: string[]
    candidates?: unknown[]
  }
}
```

Rules:
- Validate unknown response data at the service boundary.
- `WorkspaceContext` must only call `setWorkspace` when `success === true` and `workspace` is valid.
- Do not optimistically move, assign, or rewrite tasks on the frontend.

## Implementation Plan

### Step 1: Backend Repair Contracts
- Add repair models and response contracts.
- Add tests for supported types, statuses, payload validation, and response shapes.
- Confirm compatibility with existing `workspace.repair_actions`.

### Step 2: Candidate Detector
- Map existing warning codes and evaluation thresholds to repair candidates.
- Generate stable repair IDs.
- Add tests for low-confidence assignment, unassigned task, sprint overload, dependency gaps, missing QA ownership, no warnings, and candidate ordering.

### Step 3: Repair Validator
- Validate target task, sprint, dependency, and repair type rules.
- Add tests for missing tasks, missing sprints, invalid target payloads, unsupported repair types, and unsafe dependency repairs.

### Step 4: Assignment Repair
- Reuse deterministic retrieval/ranking/assignment policy for a single task.
- Add tests for successful reassignment, no candidate, ambiguous candidate, and preservation of task metadata.

### Step 5: Sprint Rebalance Repair
- Implement smallest-safe-move rebalance logic.
- Add tests for overloaded sprint repair, no safe move, dependency-protected tasks, and refreshed story point totals.

### Step 6: Dependency Repair
- Implement invalid dependency removal and unambiguous dependency reconnection.
- Add cycle prevention.
- Add tests for missing dependency removal, exact reconnection, ambiguous reconnection, and cycle rejection.

### Step 7: Repair Engine
- Dispatch validated repair actions.
- Append repair history and safe reasoning summary.
- Ensure unaffected workspace sections remain unchanged.
- Add engine tests for each repair type and append-only history behavior.

### Step 8: Repair Pipeline
- Implement candidate listing and apply workflows.
- Load, validate, mutate, refresh evaluation/warnings, persist, and return structured response.
- Add orchestration tests for success, no safe change, needs confirmation, missing workspace, persistence failure, and evaluation fail-safe behavior.

### Step 9: FastAPI Routes
- Add `GET /api/workspace/{workspace_id}/repairs`.
- Add `POST /api/workspace/{workspace_id}/repair`.
- Register router in `app/main.py`.
- Add focused route tests where FastAPI dependencies are available.
- Update `docs/api-contracts.md`.

### Step 10: Frontend Service And Hooks
- Add typed repair API service.
- Add `useRepairCandidates`.
- Add `useApplyRepair`.
- Keep state updates centralized through `WorkspaceContext`.

### Step 11: Frontend Repair Panel
- Add compact repair candidate rendering in the right sidebar.
- Add apply, loading, success, no-op, and failure states.
- Show recent repair history from workspace state if available.
- Keep warning and evaluation panels visible.

### Step 12: Optional Streaming
- Add repair streaming only after non-streaming repair flow passes backend and frontend verification.
- Stream repair lifecycle, validation, mutation, evaluation refresh, persistence, and final workspace update events.
- Reuse existing SSE event envelope.

### Step 13: Verification
- Run focused backend tests for repair, validation, evaluation, workspace, orchestration, and retrieval/assignment as needed.
- Run full backend pytest if existing unrelated validation failures are resolved; otherwise document unchanged pre-existing failures.
- Run frontend production build.
- Run lint and document existing generated shadcn warnings if unchanged.
- Manually verify repair candidate list and each supported repair action.

### Step 14: Documentation
- Update `docs/api-contracts.md`.
- Update `context/phase-2/progress-tracker.md`.
- Update architecture docs only if workspace state shape, orchestration boundaries, or repair invariants change.

## Testing Strategy

### Backend
- Candidate detector returns stable candidates from warning codes.
- Candidate detector prioritizes critical warnings.
- Candidate detector returns no candidates when no repairable issues exist.
- Validator rejects invalid targets and unsupported repair types.
- Assignment repair updates only the targeted task.
- Assignment repair returns no safe change when no candidate is suitable.
- Sprint rebalance moves the smallest safe task set.
- Sprint rebalance does not break dependency references.
- Dependency repair removes invalid references safely.
- Dependency repair reconnects only unambiguous matches.
- Dependency repair rejects cycle creation.
- QA repair selects QA-capable employees only.
- Repair engine appends repair history.
- Repair engine appends safe reasoning summaries.
- Repair pipeline does not persist on validation failure.
- Repair pipeline refreshes evaluation and warnings after success.
- API routes return structured success and error contracts.

### Frontend
- Production build passes.
- Repair API rejects malformed responses.
- Repair candidate panel renders empty, loading, success, and failure states.
- Apply button disables during generation, editing, or repair.
- Successful repair updates `WorkspaceContext` from backend workspace only.
- Failed repair preserves current workspace.
- No frontend-only mutation occurs.

## Manual Verification
1. Generate or hydrate a workspace with warnings.
2. Open repair candidates in the right sidebar.
3. Apply a low-confidence assignment repair.
4. Confirm assignee changes only after backend response.
5. Confirm evaluation and warnings refresh.
6. Apply a sprint rebalance repair.
7. Confirm only safe tasks move and story point totals improve.
8. Apply a dependency repair.
9. Confirm invalid dependencies are removed or safely reconnected.
10. Apply a QA ownership repair.
11. Confirm QA ownership warnings improve when a QA-capable candidate exists.
12. Trigger a no-safe-change case.
13. Confirm workspace does not mutate and feedback is actionable.
14. Reload the workspace through `GET /api/workspace/{workspace_id}`.
15. Confirm repair history and reasoning summaries persist.

## Acceptance Criteria
1. Users can view deterministic repair candidates for a persisted workspace.
2. Repair candidates are derived from existing evaluation and warning outputs.
3. Users can apply one repair at a time through backend APIs.
4. Successful repairs mutate only targeted workspace sections.
5. Failed, ambiguous, unsupported, or no-safe-change repairs do not mutate workspace state.
6. Repair actions are appended to workspace repair history.
7. Safe reasoning summaries are appended after successful repairs.
8. Evaluation and warnings refresh after successful repairs.
9. Updated workspace is persisted and reloadable.
10. Frontend updates only from backend returned `WorkspaceState`.
11. Sprint canvas remains the primary surface during repair.
12. No autonomous loops, hidden repairs, full workspace regeneration, or frontend-only mutation are introduced.
13. `docs/api-contracts.md` and `context/phase-2/progress-tracker.md` are updated.

## Risks

Risk: Self-healing appears autonomous or unpredictable.

Mitigation:
```txt
Generate deterministic repair candidates and require explicit apply actions in the first slice.
```

Risk: Repair logic duplicates conversational editing operation logic.

Mitigation:
```txt
Keep repair engine focused on warning-driven fixes and reuse operation-style mutation helpers only when boundaries are clean.
```

Risk: Sprint rebalance creates dependency regressions.

Mitigation:
```txt
Prefer smallest safe moves, reject dependency-breaking moves, and test dependency preservation explicitly.
```

Risk: Assignment repair reintroduces excessive LLM usage.

Mitigation:
```txt
Use existing deterministic assignment policy first and preserve LLM tie-break gates for genuinely ambiguous cases only.
```

Risk: Users mistake MARK_REVIEW_REQUIRED for an actual fix.

Mitigation:
```txt
Label it as a review annotation and do not suppress unresolved critical warnings.
```

## Definition Of Done
Self-Healing Planning is complete when a user can load a persisted workspace, inspect repair candidates derived from warnings and evaluation thresholds, apply a localized deterministic repair, and see the updated persisted workspace with refreshed evaluation, warnings, repair history, and safe reasoning summaries without any uncontrolled regeneration, hidden repair execution, or frontend-only mutation.
