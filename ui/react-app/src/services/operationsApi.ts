// Interfaces for operations API client contracts
export interface PostOperationsRequest {
  workspace_id: string
  operation: any
}

export interface PostOperationsResponse { workspace: any }
