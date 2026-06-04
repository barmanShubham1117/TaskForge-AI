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

