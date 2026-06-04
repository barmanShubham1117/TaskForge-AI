import { useCallback, useEffect, useRef } from 'react'
import { generatePlanStream } from '../services/generatePlanStream'
import { SseClientError } from '../services/sseClient'
import { useWorkspace } from './useWorkspace'
import type { WorkflowError } from '../types/workflow'

export interface UseGenerateSprintPlanResult {
  start: (transcript: string) => Promise<void>
  cancel: () => void
  retry: () => Promise<void>
  isGenerating: boolean
}

const isAbortError = (error: unknown): error is DOMException =>
  error instanceof DOMException && error.name === 'AbortError'

const toWorkflowError = (error: unknown): WorkflowError => {
  if (error instanceof SseClientError) {
    return {
      code: error.code,
      message: error.message,
      recoverable: true,
    }
  }

  if (error instanceof Error) {
    return {
      code: 'NETWORK_ERROR',
      message: error.message,
      recoverable: true,
    }
  }

  return {
    code: 'UNKNOWN_ERROR',
    message: 'An unknown generation error occurred.',
    recoverable: true,
  }
}

export function useGenerateSprintPlan(): UseGenerateSprintPlanResult {
  const {
    applyStreamEvent,
    setWorkflowCancelled,
    setWorkflowConnecting,
    setWorkflowError,
    setWorkflowStreamOpened,
    workflow,
  } = useWorkspace()
  const controllerRef = useRef<AbortController | null>(null)
  const lastTranscriptRef = useRef<string>('')
  const receivedWorkspaceRef = useRef(false)

  useEffect(
    () => () => {
      controllerRef.current?.abort()
    },
    [],
  )

  const isGenerating = workflow.status === 'connecting' || workflow.status === 'streaming'

  const start = useCallback(
    async (transcript: string) => {
      const trimmedTranscript = transcript.trim()

      if (!trimmedTranscript) {
        setWorkflowError({
          code: 'EMPTY_TRANSCRIPT',
          message: 'Add a transcript before generating a sprint plan.',
          recoverable: true,
        })
        return
      }

      if (controllerRef.current) {
        return
      }

      const controller = new AbortController()
      controllerRef.current = controller
      receivedWorkspaceRef.current = false
      lastTranscriptRef.current = trimmedTranscript
      setWorkflowConnecting()

      try {
        await generatePlanStream({
          transcript: trimmedTranscript,
          signal: controller.signal,
          onOpen: setWorkflowStreamOpened,
          onEvent: (event) => {
            if (event.event === 'workspace.updated') {
              receivedWorkspaceRef.current = true
            }

            applyStreamEvent(event)
          },
        })

        if (!receivedWorkspaceRef.current) {
          setWorkflowError({
            code: 'STREAM_ENDED_WITHOUT_WORKSPACE',
            message: 'The stream ended before the final workspace arrived.',
            recoverable: true,
          })
        }
      } catch (error) {
        if (isAbortError(error)) {
          setWorkflowCancelled()
        } else {
          setWorkflowError(toWorkflowError(error))
        }
      } finally {
        controllerRef.current = null
      }
    },
    [
      applyStreamEvent,
      setWorkflowCancelled,
      setWorkflowConnecting,
      setWorkflowError,
      setWorkflowStreamOpened,
    ],
  )

  const cancel = useCallback(() => {
    controllerRef.current?.abort()
  }, [])

  const retry = useCallback(async () => {
    if (!lastTranscriptRef.current || controllerRef.current) {
      return
    }

    await start(lastTranscriptRef.current)
  }, [start])

  return {
    start,
    cancel,
    retry,
    isGenerating,
  }
}
