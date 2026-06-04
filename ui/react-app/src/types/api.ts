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

export interface ClarificationQuestionResponse {
  field: string
  question: string
}

export interface ClarificationResponse {
  missing_fields: string[]
  questions: ClarificationQuestionResponse[]
  has_gaps: boolean
}

export interface ApiErrorResponse {
  error?: string
  message: string
  code?: string
}
