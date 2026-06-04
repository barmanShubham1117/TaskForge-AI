import type { ReasoningEvent } from './ReasoningEvent'
import type { CheckpointPayload, WorkflowStage } from './streaming'

export type GenerateWorkflowStatus =
  | 'idle'
  | 'connecting'
  | 'streaming'
  | 'hydrating'
  | 'completed'
  | 'failed'
  | 'cancelled'

export type WorkflowStageStatus = 'pending' | 'active' | 'completed' | 'failed'

export interface WorkflowStageState {
  stage: WorkflowStage
  label: string
  status: WorkflowStageStatus
  progress: number
  startedAt?: string
  completedAt?: string
  code?: string
  message?: string
}

export interface WorkflowError {
  code?: FrontendErrorCode | string
  message: string
  stage?: WorkflowStage
  recoverable: boolean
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
  receivedWorkspace: boolean
}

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

