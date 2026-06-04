import { useCallback, useRef, useState } from 'react'
import { applyRepair } from '../services/repairApi'
import { ApiClientError } from '../services/workspaceApi'
import type { RepairCandidate } from '../types/repair'
import { useWorkspace } from './useWorkspace'

export function useApplyRepair() {
  const { setWorkspace, workspace, workflow } = useWorkspace()
  const [activeRepairId, setActiveRepairId] = useState<string | null>(null)
  const [message, setMessage] = useState<string | null>(null)
  const controllerRef = useRef<AbortController | null>(null)

  const isBusy =
    activeRepairId !== null ||
    workflow.status === 'connecting' ||
    workflow.status === 'streaming' ||
    workflow.status === 'hydrating'

  const apply = useCallback(
    async (candidate: RepairCandidate) => {
      if (!workspace || controllerRef.current) {
        return
      }

      const controller = new AbortController()
      controllerRef.current = controller
      setActiveRepairId(candidate.repair_id)
      setMessage(null)

      try {
        const response = await applyRepair(
          workspace.workspace_id,
          {
            repair_id: candidate.repair_id,
            repair_type: candidate.repair_type,
            target: candidate.target,
          },
          controller.signal,
        )

        if (response.success && response.workspace) {
          setWorkspace(response.workspace)
          setMessage('Repair applied.')
          return
        }

        setMessage(response.errors[0]?.message ?? 'Repair could not be applied.')
      } catch (cause: unknown) {
        if (cause instanceof DOMException && cause.name === 'AbortError') {
          return
        }

        setMessage(
          cause instanceof ApiClientError
            ? cause.message
            : 'Repair could not be applied.',
        )
      } finally {
        controllerRef.current = null
        setActiveRepairId(null)
      }
    },
    [setWorkspace, workspace],
  )

  return {
    apply,
    activeRepairId,
    isBusy,
    message,
  }
}
