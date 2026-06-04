import type { ReasoningEvent } from './ReasoningEvent'
import type { WorkspaceState } from './WorkspaceState'

export const streamEventNames = [
  'workflow.started',
  'workflow.completed',
  'workflow.failed',
  'stage.started',
  'stage.completed',
  'checkpoint.passed',
  'checkpoint.failed',
  'reasoning.generated',
  'workspace.assembled',
  'workspace.persisted',
  'workspace.updated',
  'stream.keepalive',
  'export.started',
  'export.validation.passed',
  'export.validation.failed',
  'export.credentials.validated',
  'export.board.creating',
  'export.board.created',
  'export.list.creating',
  'export.list.created',
  'export.card.creating',
  'export.card.created',
  'export.card.failed',
  'export.progress',
  'export.history.updated',
  'export.completed',
  'export.failed',
  'export.cancelled',
] as const

export type StreamEventName = (typeof streamEventNames)[number]

export const workflowStages = [
  'clarification',
  'planner',
  'retrieval',
  'assignment',
  'evaluation',
  'validation',
  'assembly',
  'persistence',
] as const

export type WorkflowStage = (typeof workflowStages)[number]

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

export interface StreamEventEnvelope<TPayload = StreamEventPayload> {
  event: StreamEventName
  timestamp: string
  workspace_id: string | null
  sequence: number
  payload: TPayload
}

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null

export const isStreamEventName = (value: unknown): value is StreamEventName =>
  typeof value === 'string' && streamEventNames.includes(value as StreamEventName)

export const isWorkflowStage = (value: unknown): value is WorkflowStage =>
  typeof value === 'string' && workflowStages.includes(value as WorkflowStage)

export const isReasoningEvent = (value: unknown): value is ReasoningEvent => {
  if (!isRecord(value)) {
    return false
  }

  return (
    typeof value.timestamp === 'string' &&
    typeof value.event_type === 'string' &&
    typeof value.title === 'string' &&
    typeof value.summary === 'string'
  )
}

export const isWorkspaceState = (value: unknown): value is WorkspaceState => {
  if (!isRecord(value)) {
    return false
  }

  return (
    typeof value.workspace_id === 'string' &&
    isRecord(value.transcript) &&
    isRecord(value.plan) &&
    Array.isArray(value.plan.sprints) &&
    isRecord(value.evaluation) &&
    Array.isArray(value.warnings) &&
    Array.isArray(value.reasoning) &&
    Array.isArray(value.operations_history) &&
    isRecord(value.metadata) &&
    Array.isArray(value.repair_actions)
  )
}

const isPayloadObject = (value: unknown): value is Record<string, unknown> => isRecord(value)

const isValidPayloadForEvent = (event: StreamEventName, payload: unknown): payload is StreamEventPayload => {
  if (!isPayloadObject(payload)) {
    return false
  }

  if (event === 'workspace.updated') {
    return isWorkspaceState(payload.workspace)
  }

  if (event === 'reasoning.generated') {
    return typeof payload.workspace_id === 'string' && isReasoningEvent(payload.reasoning)
  }

  if (event === 'stage.started' || event === 'stage.completed') {
    return (
      typeof payload.workspace_id === 'string' &&
      isWorkflowStage(payload.stage) &&
      typeof payload.label === 'string' &&
      typeof payload.progress === 'number'
    )
  }

  if (event === 'checkpoint.passed' || event === 'checkpoint.failed') {
    return (
      typeof payload.workspace_id === 'string' &&
      isWorkflowStage(payload.stage) &&
      typeof payload.code === 'string' &&
      (payload.status === 'passed' || payload.status === 'failed') &&
      typeof payload.message === 'string'
    )
  }

  if (event === 'workflow.failed') {
    return typeof payload.message === 'string'
  }

  return true
}

export const isStreamEventEnvelope = (value: unknown): value is StreamEventEnvelope => {
  if (!isRecord(value) || !isStreamEventName(value.event)) {
    return false
  }

  if (
    typeof value.timestamp !== 'string' ||
    typeof value.sequence !== 'number' ||
    value.sequence < 1 ||
    (value.workspace_id !== null && typeof value.workspace_id !== 'string')
  ) {
    return false
  }

  return isValidPayloadForEvent(value.event, value.payload)
}
