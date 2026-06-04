# Feature Specification
# TaskForge AI - Phase 2
# Task 16: Frontend Generate Sprint Plan SSE Integration

Version: 1.0
Priority: High
Dependencies: Task 11 (Planner Pipeline Orchestrator), Task 12 (SQLite Workspace Persistence), Task 13 (Workspace Persistence Integration), Task 15 (Backend SSE Streaming)
Owner: AI Agent

---

# Status

- Status: Implemented
- Date: 2026-06-04
- Scope: React frontend integration for the real backend generate-plan workflow
- Primary goal: Replace mock/fixed workspace generation with production-ready FastAPI generate-plan streaming while preserving WorkspaceState as the single source of truth

---

# Implementation Notes

- Implemented on 2026-06-04.
- The frontend now uses fetch-based POST SSE streaming instead of mock generation.
- `WorkspaceState` remains authoritative for sprint plan, evaluation, warnings, metadata, operations history, repair actions, and persisted reasoning.
- Workflow progress, checkpoints, and temporary streamed reasoning remain non-authoritative UI state.
- Frontend hydration stores only `taskforge:lastWorkspaceId` in `localStorage`.
- Local backend CORS support was added for Vite origins so browser preflight requests can reach `POST /api/generate-plan/stream`.
- Evaluation metric rendering handles backend mixed-unit scores:
  - `context_relevance`, `assignment_confidence`, and `retrieval_precision` are ratios from `0..1`.
  - `sprint_balance` is a score from `0..100`.
  - `workload_distribution` is workload standard deviation in story points, not a percentage.

---

# Objective

Integrate the real backend Generate Sprint Plan workflow into the existing React frontend.

The React app currently renders sprint plans, reasoning, assignments, evaluation data, warnings, and workflow states from mock or fixed contract-based data. This task replaces the mock planning path with a production-ready integration of:

```txt
POST /api/generate-plan/stream
GET /api/workspace/{workspace_id}
```

The UI must consume Server-Sent Events for real-time progress, reasoning, checkpoint, and final workspace updates while keeping the persisted `WorkspaceState` as the authoritative state object.

The experience must continue to feel like an AI delivery planning workspace, not a chatbot.

---

# Problem Statement

The backend now exposes a real streaming planning workflow, but the frontend still:

- imports mock workspace data directly,
- simulates generation with `setTimeout`,
- keeps workflow status local to `WorkspacePanel`,
- uses loose `any` API contracts,
- has only a minimal `sseClient.ts` event interface,
- does not hydrate persisted workspaces,
- does not show backend progress/checkpoint state,
- does not support request cancellation,
- and does not recover from streaming failures.

TaskForge AI Phase 2 needs the frontend to become a typed consumer of the backend planning pipeline without moving orchestration or business logic into React.

---

# Non-Negotiable Constraints

1. Preserve `WorkspaceState` as the single source of truth.
2. Use SSE for live workflow updates.
3. Do not introduce WebSockets.
4. Do not introduce Redux, Zustand, MobX, XState, or another global state library.
5. Do not put orchestration, evaluation, assignment, validation, or repair logic in the frontend.
6. Keep frontend state serializable.
7. Maintain strict TypeScript typing.
8. Avoid `any` in new or updated frontend service, hook, context, and component contracts.
9. Treat streamed events as informational until the final persisted workspace is received or hydrated.
10. Do not expose raw chain-of-thought, prompts, model traces, or raw provider responses.
11. Do not redesign the app into a chat interface.
12. Keep the sprint workspace visible as the primary surface.
13. Do not modify generated shadcn/ui primitives unless explicitly required.
14. Keep mock data available only as development fallback or test fixtures, not as the production generation path.

---

# Current Frontend Baseline

Existing relevant files:

```txt
ui/react-app/src/App.tsx
ui/react-app/src/layouts/AppShell.tsx
ui/react-app/src/layouts/LeftSidebar.tsx
ui/react-app/src/layouts/RightSidebar.tsx
ui/react-app/src/layouts/WorkspaceContainer.tsx
ui/react-app/src/panels/workspace/WorkspacePanel.tsx
ui/react-app/src/components/workspace/TranscriptInput.tsx
ui/react-app/src/components/workspace/ReasoningTimeline.tsx
ui/react-app/src/components/workspace/SprintBoard.tsx
ui/react-app/src/components/workspace/TaskCard.tsx
ui/react-app/src/components/metrics/*
ui/react-app/src/components/warnings/WarningsWidget.tsx
ui/react-app/src/services/workspaceApi.ts
ui/react-app/src/services/sseClient.ts
ui/react-app/src/types/*
ui/react-app/src/mocks/*
```

Current mock-driven behavior:

```txt
WorkspacePanel owns transcript and simulated clarification state.
Generate plan runs setTimeout.
Workspace rendering imports workspaceMock, reasoning mock, plans mock, evaluation mock, and warning mock.
Right sidebar widgets read mock data internally or through fixed imports.
Services expose placeholder interfaces with `any`.
```

The implementation must incrementally replace this behavior with typed real data flow.

---

# Target Architecture

The frontend should use a thin, typed state boundary:

```txt
services/
  apiConfig.ts
  workspaceApi.ts
  generatePlanStream.ts
  sseClient.ts

types/
  api.ts
  streaming.ts
  workflow.ts
  WorkspaceState.ts
  ...

context/
  WorkspaceContext.tsx

hooks/
  useWorkspace.ts
  useGenerateSprintPlan.ts
  useWorkspaceHydration.ts

components/
  workspace/
    TranscriptInput.tsx
    WorkflowProgress.tsx
    ReasoningTimeline.tsx
    SprintBoard.tsx
  metrics/
  warnings/

panels/
  workspace/
    WorkspacePanel.tsx
```

Responsibilities:

- Services perform HTTP and SSE communication only.
- Context owns the current `WorkspaceState` and workflow metadata.
- Hooks coordinate service calls, cancellation, retry, and state dispatch.
- Components render state and raise user intents.
- Backend remains responsible for planning, assignment, evaluation, validation, persistence, and reasoning artifacts.

---

# Data Flow

## Generate Sprint Plan

```txt
User enters transcript
  -> clicks Generate plan
  -> useGenerateSprintPlan.start(transcript)
  -> POST /api/generate-plan/stream
  -> frontend consumes SSE frames
  -> progress/checkpoint/reasoning events update non-authoritative workflow UI
  -> workspace.updated event provides final WorkspaceState
  -> context stores WorkspaceState as authoritative
  -> optional hydration verifies/pulls GET /api/workspace/{workspace_id}
  -> sprint board, evaluation, warnings, reasoning, and metadata render from context
```

## Workspace Hydration

Hydration should support:

```txt
Initial app load with a saved workspace ID
Manual workspace refresh after generation
Recovery after stream interruption when workspace_id is known
Future recent-plan selection
```

Preferred first implementation:

```txt
Read last workspace ID from localStorage.
If present, call GET /api/workspace/{workspace_id}.
If successful, set WorkspaceState in context.
If missing/corrupted/not found, clear the stored ID and show an empty workspace state.
```

Do not persist full workspace snapshots in localStorage in this task.

---

# Backend API Contracts

Base API path must be configurable:

```txt
VITE_API_BASE_URL=http://localhost:8000/api
```

Fallback for local development:

```txt
http://localhost:8000/api
```

## POST /api/generate-plan/stream

Request:

```ts
interface GeneratePlanRequest {
  transcript: string
}
```

Response:

```txt
Content-Type: text/event-stream
```

Each SSE frame contains a JSON `StreamEventEnvelope`.

## GET /api/workspace/{workspace_id}

Response:

```ts
interface GetWorkspaceResponse {
  workspace: WorkspaceState
}
```

## Existing Non-Streaming Endpoint

Keep support for:

```txt
POST /api/generate-plan
```

Use it only as an explicit fallback when streaming is unavailable and retry fallback is enabled. The default UI path should use SSE.

---

# TypeScript Types

Add or update:

```txt
ui/react-app/src/types/api.ts
ui/react-app/src/types/streaming.ts
ui/react-app/src/types/workflow.ts
```

## API Types

```ts
import type { WorkspaceState } from './WorkspaceState'

export interface GeneratePlanRequest {
  transcript: string
}

export interface GeneratePlanResponse {
  workspace: WorkspaceState
}

export interface GetWorkspaceResponse {
  workspace: WorkspaceState
}

export interface ApiErrorResponse {
  error?: string
  message: string
  code?: string
}
```

## Streaming Event Types

Supported event names:

```ts
export type StreamEventName =
  | 'workflow.started'
  | 'workflow.completed'
  | 'workflow.failed'
  | 'stage.started'
  | 'stage.completed'
  | 'checkpoint.passed'
  | 'checkpoint.failed'
  | 'reasoning.generated'
  | 'workspace.assembled'
  | 'workspace.persisted'
  | 'workspace.updated'
  | 'stream.keepalive'
```

Stage names:

```ts
export type WorkflowStage =
  | 'clarification'
  | 'planner'
  | 'retrieval'
  | 'assignment'
  | 'evaluation'
  | 'validation'
  | 'assembly'
  | 'persistence'
```

Event envelope:

```ts
export interface StreamEventEnvelope<TPayload = StreamEventPayload> {
  event: StreamEventName
  timestamp: string
  workspace_id: string | null
  sequence: number
  payload: TPayload
}
```

Payload union:

```ts
import type { ReasoningEvent } from './ReasoningEvent'
import type { WorkspaceState } from './WorkspaceState'

export interface WorkflowStartedPayload {
  workspace_id: string
  transcript_received: boolean
}

export interface StageProgressPayload {
  workspace_id: string
  stage: WorkflowStage
  label: string
  progress: number
}

export interface CheckpointPayload {
  workspace_id: string
  stage: WorkflowStage
  code: string
  status: 'passed' | 'failed'
  message: string
}

export interface ReasoningGeneratedPayload {
  workspace_id: string
  reasoning: ReasoningEvent
}

export interface WorkspaceStatusPayload {
  workspace_id: string
  status: 'assembled' | 'persisted'
}

export interface WorkspaceUpdatedPayload {
  workspace: WorkspaceState
}

export interface WorkflowFailedPayload {
  workspace_id?: string
  stage?: WorkflowStage
  code?: string
  message: string
}

export interface WorkflowCompletedPayload {
  workspace_id: string
  progress: 1
}

export interface KeepalivePayload {
  workspace_id?: string
}

export type StreamEventPayload =
  | WorkflowStartedPayload
  | StageProgressPayload
  | CheckpointPayload
  | ReasoningGeneratedPayload
  | WorkspaceStatusPayload
  | WorkspaceUpdatedPayload
  | WorkflowFailedPayload
  | WorkflowCompletedPayload
  | KeepalivePayload
```

Do not use `any`. If a payload is unknown before validation, type it as `unknown` and parse it.

## Workflow UI Types

```ts
export type GenerateWorkflowStatus =
  | 'idle'
  | 'connecting'
  | 'streaming'
  | 'hydrating'
  | 'completed'
  | 'failed'
  | 'cancelled'

export interface WorkflowStageState {
  stage: WorkflowStage
  label: string
  status: 'pending' | 'active' | 'completed' | 'failed'
  progress: number
  startedAt?: string
  completedAt?: string
  code?: string
  message?: string
}

export interface GenerateWorkflowState {
  status: GenerateWorkflowStatus
  workspaceId: string | null
  progress: number
  activeStage: WorkflowStage | null
  stages: WorkflowStageState[]
  checkpoints: CheckpointPayload[]
  streamedReasoning: ReasoningEvent[]
  error: WorkflowError | null
  canRetry: boolean
  canCancel: boolean
  lastSequence: number
}

export interface WorkflowError {
  code?: string
  message: string
  stage?: WorkflowStage
  recoverable: boolean
}
```

---

# Runtime Validation

Because SSE payloads enter the app as strings, validate parsed data at the service boundary.

Do not add a validation library unless already present. Use narrow type guards:

```txt
isStreamEventEnvelope(value: unknown): value is StreamEventEnvelope
isWorkspaceState(value: unknown): value is WorkspaceState
isReasoningEvent(value: unknown): value is ReasoningEvent
```

Validation requirements:

- Event name must be supported.
- Sequence must be a positive number.
- Timestamp must be a string.
- Payload must be an object.
- `workspace.updated` payload must contain a valid `workspace`.
- `reasoning.generated` payload must contain a safe `ReasoningEvent`.
- Invalid events should be logged to console in development and ignored unless they are terminal failures.

Do not render unvalidated unknown payloads.

---

# Service Layer Design

## apiConfig.ts

Create:

```txt
ui/react-app/src/services/apiConfig.ts
```

Responsibilities:

```ts
export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api'
```

Normalize trailing slashes so endpoint builders do not duplicate slashes.

## workspaceApi.ts

Replace loose `any` contracts with typed functions:

```ts
import type {
  GeneratePlanRequest,
  GeneratePlanResponse,
  GetWorkspaceResponse,
} from '../types/api'

export async function generatePlan(
  request: GeneratePlanRequest,
  signal?: AbortSignal,
): Promise<GeneratePlanResponse>

export async function getWorkspace(
  workspaceId: string,
  signal?: AbortSignal,
): Promise<GetWorkspaceResponse>
```

Error handling:

- Throw a typed `ApiClientError`.
- Include `status`, `code`, and `message` when available.
- Do not swallow backend errors.

## sseClient.ts

Replace the current minimal interface with a small fetch-based SSE parser.

Do not use `EventSource` for `POST` streaming because native `EventSource` only supports `GET`.

Required interface:

```ts
import type { StreamEventEnvelope } from '../types/streaming'

export interface SseRequestOptions<TBody> {
  url: string
  body: TBody
  signal?: AbortSignal
  onEvent: (event: StreamEventEnvelope) => void
  onOpen?: () => void
}

export async function streamSsePost<TBody>(
  options: SseRequestOptions<TBody>,
): Promise<void>
```

Implementation requirements:

- Use `fetch`.
- Set `Content-Type: application/json`.
- Set `Accept: text/event-stream`.
- Read from `response.body.getReader()`.
- Decode chunks with `TextDecoder`.
- Parse SSE frames separated by blank lines.
- Support multiple frames in one chunk.
- Support partial frames across chunks.
- Parse `event:` and `data:` lines.
- Ignore comment lines beginning with `:`.
- Validate JSON data before emitting.
- Honor `AbortSignal`.
- Throw a typed streaming error on non-2xx responses.
- Throw a typed streaming error when `response.body` is missing.

Do not implement reconnection inside this low-level client. Retry belongs in the hook.

## generatePlanStream.ts

Create:

```txt
ui/react-app/src/services/generatePlanStream.ts
```

Responsibilities:

- Build `/generate-plan/stream` URL.
- Call `streamSsePost`.
- Expose a domain-specific function:

```ts
export interface GeneratePlanStreamOptions {
  transcript: string
  signal?: AbortSignal
  onEvent: (event: StreamEventEnvelope) => void
  onOpen?: () => void
}

export async function generatePlanStream(
  options: GeneratePlanStreamOptions,
): Promise<void>
```

This file must not update React state directly.

---

# React Context Integration

Create:

```txt
ui/react-app/src/context/WorkspaceContext.tsx
```

Expose:

```ts
interface WorkspaceContextValue {
  workspace: WorkspaceState | null
  workflow: GenerateWorkflowState
  setWorkspace: (workspace: WorkspaceState | null) => void
  resetWorkspace: () => void
  applyStreamEvent: (event: StreamEventEnvelope) => void
  setWorkflowError: (error: WorkflowError) => void
  resetWorkflow: () => void
}
```

Provider rules:

- Use `useReducer` for predictable state transitions.
- Keep reducer actions explicit and serializable.
- Store final workspace only when `workspace.updated` arrives or hydration succeeds.
- Store streamed reasoning separately while generation is in progress.
- After final workspace is set, render authoritative `workspace.reasoning`.
- Do not duplicate sprint plan, evaluation, warnings, or assignments outside `workspace`.
- Store the last successful workspace ID in localStorage.
- Clear stored workspace ID when hydration returns not found or corrupted.

Reducer actions:

```txt
WORKFLOW_RESET
WORKFLOW_CONNECTING
WORKFLOW_STREAM_OPENED
STREAM_EVENT_RECEIVED
WORKSPACE_SET
WORKSPACE_CLEAR
WORKFLOW_FAILED
WORKFLOW_CANCELLED
HYDRATION_STARTED
HYDRATION_COMPLETED
HYDRATION_FAILED
```

Event mapping:

- `workflow.started`: set status `streaming`, set `workspaceId`, enable cancel.
- `stage.started`: mark active stage and progress.
- `stage.completed`: mark stage completed and progress.
- `checkpoint.passed`: append checkpoint and mark stage message.
- `checkpoint.failed`: append checkpoint, mark stage failed, set recoverable error.
- `reasoning.generated`: append to `streamedReasoning`.
- `workspace.assembled`: mark assembly completed or status available.
- `workspace.persisted`: mark persistence completed.
- `workspace.updated`: set authoritative workspace, set `workspaceId`, persist last workspace ID.
- `workflow.completed`: set progress `1`, status `completed`, disable cancel.
- `workflow.failed`: set status `failed`, set error, disable cancel, allow retry.
- `stream.keepalive`: update last sequence only; do not change UI state.

---

# Custom Hooks

## useWorkspace.ts

Create:

```txt
ui/react-app/src/hooks/useWorkspace.ts
```

Returns `WorkspaceContextValue` and throws a clear error if used outside provider.

## useGenerateSprintPlan.ts

Create:

```txt
ui/react-app/src/hooks/useGenerateSprintPlan.ts
```

Interface:

```ts
export interface UseGenerateSprintPlanResult {
  start: (transcript: string) => Promise<void>
  cancel: () => void
  retry: () => Promise<void>
  isGenerating: boolean
}
```

Responsibilities:

- Validate transcript is not empty before calling backend.
- Create an `AbortController` per generation.
- Store the last transcript in a ref for retry.
- Reset workflow state before starting.
- Call `generatePlanStream`.
- Dispatch stream events through `applyStreamEvent`.
- On `AbortError`, mark workflow `cancelled`.
- On stream failure before final workspace, mark workflow `failed`.
- On successful stream completion without `workspace.updated`, mark workflow `failed` with `STREAM_ENDED_WITHOUT_WORKSPACE`.
- Prevent concurrent generations.
- Disable retry while a generation is active.
- Cleanup abort controller on unmount.

Fallback behavior:

- Default: no automatic fallback to non-streaming `POST /api/generate-plan`.
- Optional implementation flag: allow one manual retry using non-streaming endpoint only if SSE fails before `workflow.started`.
- If fallback is implemented, it must still set final `WorkspaceState` through context and mark workflow as completed.

## useWorkspaceHydration.ts

Create:

```txt
ui/react-app/src/hooks/useWorkspaceHydration.ts
```

Responsibilities:

- On provider/app mount, read `taskforge:lastWorkspaceId` from localStorage.
- Fetch `GET /api/workspace/{workspace_id}`.
- Set workspace on success.
- Set hydration error on recoverable failure.
- Clear stale localStorage ID on 404 or structured missing workspace errors.
- Avoid hydrating while generation is active.

---

# UI State Transitions

## Empty State

When no workspace exists:

- Show transcript input as primary action.
- Show compact empty panels for sprint board, reasoning, evaluation, and warnings.
- Do not show mock sprint plans as if they are real.
- Development mocks may be imported only in test/story/demo paths, not the production app path.

## Connecting

After user clicks Generate plan:

- Disable Generate button.
- Enable Cancel button.
- Show status as connecting.
- Render skeleton/progress shell in the workspace canvas.
- Keep existing transcript visible.

## Streaming

While SSE events arrive:

- Show active stage.
- Update progress indicator.
- Append safe reasoning summaries to the reasoning timeline.
- Show checkpoint pass/failure markers.
- Keep sprint board in pending state until the final workspace arrives.
- Do not synthesize sprint cards from partial events.

## Workspace Updated

When `workspace.updated` arrives:

- Set `workspace` in context.
- Render sprints from `workspace.plan.sprints`.
- Render evaluation from `workspace.evaluation`.
- Render warnings from `workspace.warnings`.
- Render reasoning from `workspace.reasoning`, with streamed reasoning only as a temporary bridge if needed.
- Update top-level metadata from `workspace.metadata`.

## Completed

When `workflow.completed` arrives:

- Mark progress as 100%.
- Disable Cancel.
- Enable Generate for a new transcript.
- Keep Retry hidden or disabled.

## Failed

When `workflow.failed` or a stream error occurs:

- Show an inline error state in the workspace panel.
- Preserve the transcript.
- Preserve the last successful workspace if one exists.
- Do not clear authoritative workspace unless the user starts a new generation.
- Enable Retry if the error is recoverable.

## Cancelled

When the user cancels:

- Abort the fetch stream.
- Mark status `cancelled`.
- Preserve transcript.
- Preserve previous successful workspace if one exists.
- Do not treat cancellation as backend failure.

---

# Component Changes

## App.tsx

Wrap `AppShell` in `WorkspaceProvider`.

```tsx
<WorkspaceProvider>
  <AppShell />
</WorkspaceProvider>
```

Call `useWorkspaceHydration` from a small child component inside the provider or inside `AppShell`.

## WorkspacePanel.tsx

Replace mock generation flow with:

- `useWorkspace`
- `useGenerateSprintPlan`
- real `workspace`
- real `workflow`

Remove production imports of:

```txt
workspace.mock
reasoning.mock
conversation.mock for planning status
```

Clarification mock behavior can remain only if clarification endpoint integration is explicitly out of scope, but it must not block real generate-plan streaming. Preferred first implementation:

```txt
Generate plan sends the transcript directly to backend.
Clarification UI remains visually available only as a later workflow surface or hidden until the backend exposes clarification as a separate frontend flow.
```

## TranscriptInput.tsx

Update props:

```ts
interface TranscriptInputProps {
  transcript: string
  onTranscriptChange: (value: string) => void
  onGenerate: () => void
  onCancel?: () => void
  disabled?: boolean
  canCancel?: boolean
  status?: GenerateWorkflowStatus
  error?: WorkflowError | null
}
```

UI changes:

- Replace "Mock only" with workflow status.
- Show Generate, Cancel, and Retry where appropriate.
- Disable Generate when transcript is empty or streaming.
- Keep copy concise and workspace-oriented.

## WorkflowProgress.tsx

Create:

```txt
ui/react-app/src/components/workspace/WorkflowProgress.tsx
```

Purpose:

- Render stage progress.
- Show active stage label.
- Show checkpoint markers.
- Show workflow status.

Inputs:

```ts
interface WorkflowProgressProps {
  workflow: GenerateWorkflowState
}
```

Keep this component compact. It belongs near the transcript and/or right sidebar, not as a blocking full-screen loader.

## ReasoningTimeline.tsx

Update to use the generated `ReasoningEvent` type.

Behavior:

- If `workspace` exists, render `workspace.reasoning`.
- If generation is streaming and workspace does not exist yet, render `workflow.streamedReasoning`.
- Show a subtle streaming indicator for active generation.
- Do not render raw event payload JSON.

## SprintBoard.tsx

Update to import generated `Sprint` type instead of local duplicate interfaces.

Behavior:

- Empty state when `sprints.length === 0`.
- Skeleton/pending state while streaming.
- Preserve active sprint if the ID still exists after workspace updates.
- Reset active sprint to first sprint if the previous ID no longer exists.

## RightSidebar.tsx and Widgets

Widgets must render from context instead of mock imports:

- `ConfidenceWidget`: `workspace.evaluation` and workflow status.
- `EvaluationWidget`: `workspace.evaluation`.
- `WarningsWidget`: `workspace.warnings`.
- `WorkspaceStatsWidget`: `workspace.plan`, `workspace.metadata`, workflow state.

If no workspace exists:

- Render compact empty states.
- Do not show mock evaluation/warning values as real data.

## LeftSidebar.tsx

For this task:

- Keep visual recent plan shell if desired.
- Do not imply mock recent plans are real backend workspaces.
- Optionally rename mock labels to development examples.
- Do not implement full recent workspace listing unless a backend endpoint exists.

---

# Error Handling

## Error Categories

```ts
export type FrontendErrorCode =
  | 'EMPTY_TRANSCRIPT'
  | 'NETWORK_ERROR'
  | 'STREAM_UNAVAILABLE'
  | 'STREAM_PARSE_ERROR'
  | 'STREAM_ENDED_WITHOUT_WORKSPACE'
  | 'WORKFLOW_FAILED'
  | 'WORKSPACE_NOT_FOUND'
  | 'WORKSPACE_CORRUPTED'
  | 'REQUEST_CANCELLED'
  | 'UNKNOWN_ERROR'
```

## User-Facing Error Rules

- Show concise inline errors.
- Preserve transcript for retry.
- Preserve previous successful workspace.
- Surface backend `message` when safe and available.
- Do not show stack traces.
- Do not show raw SSE frames.
- Do not log transcript content in console.

## Developer Error Rules

In development only:

- `console.warn` ignored invalid stream events.
- `console.error` typed service failures.
- Do not log raw transcript, full workspace snapshots, prompts, or provider responses.

---

# Cancellation Support

Cancellation uses `AbortController`.

Required behavior:

- Cancel button appears while status is `connecting` or `streaming`.
- Calling cancel aborts the fetch reader.
- Hook marks workflow as `cancelled`.
- UI returns to editable state.
- Previous workspace remains visible if present.
- Partial streamed reasoning may remain in progress view until a new generation starts.
- Cancellation does not call a backend cancel endpoint because none exists yet.

Do not attempt unsafe server-side cancellation from the frontend.

---

# Retry Behavior

Retry is manual.

Required behavior:

- Retry uses the last submitted transcript.
- Retry is available only when status is `failed` or `cancelled`.
- Retry creates a fresh `AbortController`.
- Retry resets progress, checkpoints, and streamed reasoning.
- Retry does not duplicate previous streamed events.
- Retry does not clear the previous successful workspace until a new final workspace arrives.

Automatic retry is not required and should not be added by default.

---

# Persistence Considerations

Local frontend persistence:

```txt
localStorage key: taskforge:lastWorkspaceId
value: workspace.workspace_id
```

Rules:

- Persist only workspace ID, not full workspace state.
- On successful `workspace.updated`, save workspace ID.
- On successful hydration, keep workspace ID.
- On missing/corrupt workspace response, clear workspace ID.
- Do not persist transcript in this task.
- Do not persist API errors.

Backend persistence remains authoritative through SQLite.

---

# SSE Event Handling Rules

## Ordering

Events include monotonically increasing `sequence`.

Frontend handling:

- Store `lastSequence`.
- If a duplicate or older sequence arrives, ignore it.
- If a sequence gap is detected, continue processing but set a non-blocking warning in development.
- Do not request missing events.

## Terminal Events

Terminal events:

```txt
workflow.completed
workflow.failed
```

Rules:

- `workflow.completed` without prior `workspace.updated` is treated as `STREAM_ENDED_WITHOUT_WORKSPACE`.
- `workflow.failed` marks the workflow failed and leaves any previous authoritative workspace intact.
- `workspace.updated` may arrive before `workflow.completed`; this is expected.

## Partial Workspace State

Do not create partial workspace objects from stage events.

Allowed progressive state:

- progress percentage,
- active stage,
- checkpoint list,
- streamed reasoning summaries,
- workspace ID,
- persistence status.

Authoritative state:

- only `WorkspaceState` from `workspace.updated`,
- or `WorkspaceState` from `GET /api/workspace/{workspace_id}`.

---

# Loading and Progress UI

Use progressive loading states:

- compact workflow progress,
- sprint board skeletons,
- reasoning timeline streaming entries,
- subtle status chips,
- disabled buttons,
- inline errors.

Avoid:

- blocking full-screen spinners,
- long static loading screens,
- fake generated sprint cards,
- flashing layout shifts,
- chatbot-style transcript conversation as the dominant UI.

Progress values are display hints from backend events and must not be treated as exact runtime guarantees.

---

# Folder and File Changes

## New Files

```txt
ui/react-app/src/context/WorkspaceContext.tsx
ui/react-app/src/hooks/useWorkspace.ts
ui/react-app/src/hooks/useGenerateSprintPlan.ts
ui/react-app/src/hooks/useWorkspaceHydration.ts
ui/react-app/src/services/apiConfig.ts
ui/react-app/src/services/generatePlanStream.ts
ui/react-app/src/types/api.ts
ui/react-app/src/types/streaming.ts
ui/react-app/src/types/workflow.ts
ui/react-app/src/components/workspace/WorkflowProgress.tsx
```

## Updated Files

```txt
ui/react-app/src/App.tsx
ui/react-app/src/layouts/AppShell.tsx
ui/react-app/src/layouts/LeftSidebar.tsx
ui/react-app/src/layouts/RightSidebar.tsx
ui/react-app/src/panels/workspace/WorkspacePanel.tsx
ui/react-app/src/components/workspace/TranscriptInput.tsx
ui/react-app/src/components/workspace/ReasoningTimeline.tsx
ui/react-app/src/components/workspace/SprintBoard.tsx
ui/react-app/src/components/metrics/ConfidenceWidget.tsx
ui/react-app/src/components/metrics/EvaluationWidget.tsx
ui/react-app/src/components/metrics/WorkspaceStatsWidget.tsx
ui/react-app/src/components/warnings/WarningsWidget.tsx
ui/react-app/src/services/workspaceApi.ts
ui/react-app/src/services/sseClient.ts
context/phase-2/progress-tracker.md
```

## Mock Files

Do not delete mocks in this task unless tests prove they are unused.

Allowed:

- keep mocks for tests,
- keep mocks for isolated visual development,
- remove production imports from app runtime paths.

---

# Testing Strategy

The current frontend has no dedicated test script. The minimum required verification for this task is:

```txt
npm run build
npm run lint
```

If frontend test tooling is added later, cover the cases below.

## Service Tests

Required coverage when test runner exists:

- `streamSsePost` parses single event frame.
- `streamSsePost` parses multiple frames in one chunk.
- `streamSsePost` parses partial frames across chunks.
- `streamSsePost` ignores keepalive/comment lines.
- `streamSsePost` rejects invalid JSON data.
- `streamSsePost` throws typed error on non-2xx response.
- `streamSsePost` honors abort signal.
- `workspaceApi.getWorkspace` returns typed workspace.
- `workspaceApi.generatePlan` returns typed workspace for fallback path.

## Reducer Tests

Required coverage when test runner exists:

- `workflow.started` sets streaming status and workspace ID.
- `stage.started` updates active stage and progress.
- `stage.completed` completes stage.
- `checkpoint.passed` appends checkpoint.
- `checkpoint.failed` sets failed stage and recoverable error.
- `reasoning.generated` appends streamed reasoning.
- `workspace.updated` sets authoritative workspace and localStorage ID.
- `workflow.completed` requires workspace to exist.
- duplicate sequence events are ignored.
- cancellation preserves existing workspace.

## Hook Tests

Required coverage when test runner exists:

- `start` validates transcript.
- `start` prevents concurrent generation.
- `cancel` aborts request.
- `retry` uses last transcript.
- stream failure before workspace produces recoverable error.
- stream completion without workspace produces `STREAM_ENDED_WITHOUT_WORKSPACE`.
- hydration loads saved workspace ID.
- hydration clears stale workspace ID on missing workspace.

## Component Tests

Required coverage when test runner exists:

- Transcript input disables generate while streaming.
- Cancel appears while streaming.
- Workflow progress renders active stage.
- Reasoning timeline renders streamed reasoning before workspace exists.
- Sprint board renders empty state before generation.
- Sprint board renders real backend workspace after `workspace.updated`.
- Right sidebar widgets render empty states without workspace.

## Manual Verification

1. Start backend.
2. Start frontend.
3. Paste a real transcript.
4. Click Generate plan.
5. Confirm UI enters connecting/streaming state.
6. Confirm progress stages update from SSE.
7. Confirm reasoning timeline receives safe summaries.
8. Confirm sprint board remains pending until final workspace.
9. Confirm final sprints, tasks, assignees, confidence, evaluation, and warnings render from backend workspace.
10. Refresh the browser.
11. Confirm last workspace hydrates from `GET /api/workspace/{workspace_id}`.
12. Cancel a generation and confirm previous workspace remains visible.
13. Simulate backend failure and confirm retry appears.
14. Confirm no mock data appears as production output.
15. Confirm `npm run build` passes.

---

# Acceptance Criteria

Implementation is complete only when:

1. The Generate plan button calls the real backend streaming endpoint.
2. The frontend consumes `POST /api/generate-plan/stream` through fetch-based SSE parsing.
3. Native `EventSource` is not used for POST streaming.
4. WebSockets are not introduced.
5. Redux/Zustand or equivalent external global stores are not introduced.
6. New and updated frontend API contracts are strictly typed.
7. New code does not use `any`.
8. `WorkspaceState` remains the single source of truth for plan, assignments, evaluation, warnings, metadata, operations history, and repair actions.
9. Stream events update only workflow UI, progress, checkpoints, and temporary reasoning before final workspace.
10. Final sprint plan renders from backend `WorkspaceState`.
11. Evaluation widgets render from backend `workspace.evaluation`.
12. Warning widgets render from backend `workspace.warnings`.
13. Reasoning timeline renders backend `workspace.reasoning` after completion.
14. UI supports cancellation through `AbortController`.
15. UI supports manual retry after recoverable failures.
16. Hydration loads the last successful workspace by ID.
17. Previous successful workspace remains visible during failed or cancelled generation.
18. Empty states no longer present mock data as real generated output.
19. The UI remains a multi-panel AI delivery planning workspace.
20. `npm run build` passes.
21. `npm run lint` passes or any pre-existing lint failures are documented.
22. `context/phase-2/progress-tracker.md` is updated after implementation.

---

# Implementation Steps

Follow this order exactly:

1. Review existing frontend types, services, mock imports, and workspace components.
2. Add typed API, streaming, and workflow TypeScript contracts.
3. Replace loose `any` service contracts in `workspaceApi.ts`.
4. Add `apiConfig.ts`.
5. Implement fetch-based POST SSE parser in `sseClient.ts`.
6. Add `generatePlanStream.ts`.
7. Add `WorkspaceContext.tsx` with reducer-driven workspace and workflow state.
8. Add `useWorkspace.ts`.
9. Add `useGenerateSprintPlan.ts`.
10. Add `useWorkspaceHydration.ts`.
11. Wrap app with `WorkspaceProvider`.
12. Rewire `WorkspacePanel` to use real workspace and workflow state.
13. Update `TranscriptInput` for generate/cancel/retry/status states.
14. Add `WorkflowProgress`.
15. Update `ReasoningTimeline` for streamed and authoritative reasoning.
16. Update `SprintBoard` and task rendering to use generated types and empty/pending states.
17. Update right sidebar widgets to read workspace context instead of mocks.
18. Remove production mock imports from runtime planning paths.
19. Verify with backend streaming endpoint manually.
20. Run `npm run build`.
21. Run `npm run lint`.
22. Update `context/phase-2/progress-tracker.md`.

---

# Developer Guardrails

Do:

- keep API communication in services,
- keep reusable behavior in hooks,
- keep state transitions in context reducer,
- keep components presentation-focused,
- use existing generated `WorkspaceState` types,
- validate unknown stream payloads,
- preserve previous workspace during failures,
- show progress and reasoning as structured summaries,
- use existing Tailwind/shadcn visual conventions,
- keep the dark workspace layout intact.

Do not:

- move backend orchestration into React,
- compute evaluation scores in the frontend,
- rebalance tasks in the frontend,
- infer assignments from streamed text,
- construct partial workspace objects from progress events,
- expose raw chain-of-thought,
- introduce WebSockets,
- introduce Redux/Zustand,
- use mock data as production output,
- log transcripts or full workspace payloads,
- hide the sprint board behind a chatbot-like flow,
- add speculative recent-workspace backend behavior without an endpoint.

---

# Known Risks

Risk: Fetch-based SSE parsing can mishandle chunk boundaries.

Mitigation:

```txt
Parse by blank-line frame delimiters, keep a buffer across chunks, and manually verify partial frame behavior.
```

Risk: Stream can complete without a final workspace if backend fails late.

Mitigation:

```txt
Treat workflow.completed without workspace.updated as STREAM_ENDED_WITHOUT_WORKSPACE.
```

Risk: Frontend may accidentally duplicate workspace state.

Mitigation:

```txt
Only store progress/checkpoints/temporary reasoning separately. Store plan/evaluation/warnings only through WorkspaceState.
```

Risk: Existing mock-based widgets may keep stale imports.

Mitigation:

```txt
Audit runtime imports from src/mocks after implementation with rg.
```

Risk: The backend route uses `/api/generate-plan/stream`, while docs may show relative `/generate-plan/stream`.

Mitigation:

```txt
Centralize VITE_API_BASE_URL and endpoint builders in services.
```

---

# Explicit Non-Goals

This task does not implement:

```txt
WebSockets
Redux/Zustand
background job polling
server-side cancellation endpoint
recent workspace listing endpoint
clarification endpoint integration
conversational edit backend integration
repair workflow execution
Trello export streaming
voice editing
drag-and-drop task mutation
frontend evaluation scoring
frontend assignment logic
raw model reasoning display
authentication
multi-user collaboration
```

---

# Definition Of Done

The frontend Generate Sprint Plan workflow is complete when a user can paste a transcript, start generation, watch real backend SSE progress and reasoning updates, receive the final persisted workspace, and continue working in the existing multi-panel planning interface with real sprint, assignment, evaluation, warning, and reasoning data.

The implementation should make the app feel like an observable AI delivery planning workspace while keeping the backend authoritative and the frontend disciplined, typed, and maintainable.
