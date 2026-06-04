import { useEffect, useState } from 'react'
import { ApiClientError } from '../services/workspaceApi'
import { listRepairCandidates } from '../services/repairApi'
import type { RepairCandidate } from '../types/repair'
import { useWorkspace } from './useWorkspace'

export function useRepairCandidates() {
  const { workspace } = useWorkspace()
  const [repairs, setRepairs] = useState<RepairCandidate[]>([])
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!workspace) {
      setRepairs([])
      setError(null)
      return
    }

    const controller = new AbortController()
    setIsLoading(true)
    setError(null)

    listRepairCandidates(workspace.workspace_id, controller.signal)
      .then((response) => setRepairs(response.repairs))
      .catch((cause: unknown) => {
        if (cause instanceof DOMException && cause.name === 'AbortError') {
          return
        }

        setRepairs([])
        setError(
          cause instanceof ApiClientError
            ? cause.message
            : 'Unable to load repair actions.',
        )
      })
      .finally(() => setIsLoading(false))

    return () => controller.abort()
  }, [workspace])

  return { repairs, isLoading, error }
}
