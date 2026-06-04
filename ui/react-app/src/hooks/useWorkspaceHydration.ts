import { useEffect, useRef } from 'react'
import { LAST_WORKSPACE_ID_KEY } from '../context/workspaceContextCore'
import { ApiClientError, getWorkspace } from '../services/workspaceApi'
import { useWorkspace } from './useWorkspace'

export function useWorkspaceHydration() {
  const { setHydrationFailed, setHydrationStarted, setWorkspace, workflow } = useWorkspace()
  const attemptedHydrationRef = useRef(false)

  useEffect(() => {
    if (attemptedHydrationRef.current) {
      return
    }

    if (workflow.status === 'connecting' || workflow.status === 'streaming') {
      return
    }

    const workspaceId = localStorage.getItem(LAST_WORKSPACE_ID_KEY)

    if (!workspaceId) {
      return
    }

    attemptedHydrationRef.current = true
    const controller = new AbortController()
    setHydrationStarted()

    getWorkspace(workspaceId, controller.signal)
      .then((response) => {
        setWorkspace(response.workspace)
      })
      .catch((error: unknown) => {
        if (error instanceof DOMException && error.name === 'AbortError') {
          return
        }

        if (error instanceof ApiClientError) {
          setHydrationFailed({
            code: error.code ?? (error.status === 404 ? 'WORKSPACE_NOT_FOUND' : 'UNKNOWN_ERROR'),
            message: error.message,
            recoverable: error.status !== 404,
          })
          return
        }

        setHydrationFailed({
          code: 'UNKNOWN_ERROR',
          message: 'Unable to hydrate the previous workspace.',
          recoverable: true,
        })
      })

    return () => controller.abort()
  }, [setHydrationFailed, setHydrationStarted, setWorkspace, workflow.status])
}
