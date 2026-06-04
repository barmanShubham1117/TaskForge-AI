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

export interface WorkspaceSummary {
  workspace_id: string
  workspace_name: string | null
  project_name: string
  created_at: string | null
  updated_at: string | null
  status_phase: string
  sprint_count: number
  task_count: number
  warning_count: number
}

export interface ListWorkspacesResponse {
  workspaces: WorkspaceSummary[]
  total: number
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
