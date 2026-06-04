import { useCallback, useEffect, useState } from 'react'
import type { WorkspaceSummary } from '../types/api'
import type { WorkflowError } from '../types/workflow'
import { ApiClientError, listWorkspaces } from '../services/workspaceApi'

interface WorkspaceListState {
  workspaces: WorkspaceSummary[]
  total: number
  isLoading: boolean
  error: WorkflowError | null
}

const initialState: WorkspaceListState = {
  workspaces: [],
  total: 0,
  isLoading: false,
  error: null,
}

const toWorkflowError = (error: unknown): WorkflowError => {
  if (error instanceof ApiClientError) {
    return {
      code: error.code ?? 'WORKSPACE_LIST_FAILED',
      message: error.message,
      recoverable: true,
    }
  }

  return {
    code: 'WORKSPACE_LIST_FAILED',
    message: 'Workspace summaries could not be loaded.',
    recoverable: true,
  }
}

export function useWorkspaceList(refreshKey?: string | null) {
  const [state, setState] = useState<WorkspaceListState>(initialState)
  const [refreshCount, setRefreshCount] = useState(0)

  const refresh = useCallback(() => {
    setRefreshCount((current) => current + 1)
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    setState((current) => ({ ...current, isLoading: true, error: null }))

    listWorkspaces(controller.signal)
      .then((response) => {
        setState({
          workspaces: response.workspaces,
          total: response.total,
          isLoading: false,
          error: null,
        })
      })
      .catch((error: unknown) => {
        if (error instanceof DOMException && error.name === 'AbortError') {
          return
        }

        setState((current) => ({
          ...current,
          isLoading: false,
          error: toWorkflowError(error),
        }))
      })

    return () => controller.abort()
  }, [refreshCount, refreshKey])

  return { ...state, refresh }
}
