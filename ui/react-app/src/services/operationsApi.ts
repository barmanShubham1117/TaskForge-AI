import type { Operation } from '../types/Operation'
import type { WorkspaceState } from '../types/WorkspaceState'

// Interfaces for operations API client contracts
export interface PostOperationsRequest {
  workspace_id: string
  operation: Operation
}

export interface PostOperationsResponse { workspace: WorkspaceState }
