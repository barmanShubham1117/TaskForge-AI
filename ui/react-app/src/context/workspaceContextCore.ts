import { createContext } from 'react'
import type { WorkspaceState } from '../types/WorkspaceState'
import type { StreamEventEnvelope } from '../types/streaming'
import type { GenerateWorkflowState, WorkflowError } from '../types/workflow'

export const LAST_WORKSPACE_ID_KEY = 'taskforge:lastWorkspaceId'

export interface WorkspaceContextValue {
  workspace: WorkspaceState | null
  workflow: GenerateWorkflowState
  setWorkspace: (workspace: WorkspaceState | null) => void
  resetWorkspace: () => void
  applyStreamEvent: (event: StreamEventEnvelope) => void
  setWorkflowConnecting: () => void
  setWorkflowStreamOpened: () => void
  setWorkflowError: (error: WorkflowError) => void
  setWorkflowCancelled: () => void
  setHydrationStarted: () => void
  setHydrationFailed: (error: WorkflowError) => void
  resetWorkflow: () => void
}

export const WorkspaceContext = createContext<WorkspaceContextValue | null>(null)

