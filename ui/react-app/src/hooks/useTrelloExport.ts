import { useCallback, useRef, useState } from 'react'
import { streamTrelloExport, validateTrelloExport } from '../services/exportApi'
import { ApiClientError } from '../services/workspaceApi'
import type {
  ExportBoardRef,
  ExportError,
  ExportProgressPayload,
  ExportStatus,
  ExportSummary,
  ExportValidationResponse,
  TrelloExportRequest,
} from '../types/export'
import type { StreamEventEnvelope } from '../types/streaming'

export interface TrelloExportState {
  status: 'idle' | 'validating' | 'ready' | 'streaming' | 'completed' | 'partial_success' | 'failed'
  validation: ExportValidationResponse | null
  events: StreamEventEnvelope[]
  message: string | null
  board: ExportBoardRef | null
  summary: ExportSummary | null
  errors: ExportError[]
}

const initialState: TrelloExportState = {
  status: 'idle',
  validation: null,
  events: [],
  message: null,
  board: null,
  summary: null,
  errors: [],
}

const isExportPayload = (payload: unknown): payload is ExportProgressPayload =>
  typeof payload === 'object' && payload !== null

export function useTrelloExport(workspaceId: string | null) {
  const [state, setState] = useState<TrelloExportState>(initialState)
  const controllerRef = useRef<AbortController | null>(null)

  const reset = useCallback(() => {
    controllerRef.current?.abort()
    controllerRef.current = null
    setState(initialState)
  }, [])

  const validate = useCallback(
    async (request: TrelloExportRequest) => {
      if (!workspaceId) return
      controllerRef.current?.abort()
      const controller = new AbortController()
      controllerRef.current = controller
      setState({ ...initialState, status: 'validating', message: 'Validating export readiness.' })

      try {
        const validation = await validateTrelloExport(workspaceId, request, controller.signal)
        setState({
          ...initialState,
          status: validation.success && validation.data?.ready ? 'ready' : 'failed',
          validation,
          message: validation.success ? 'Export preview is ready.' : validation.errors[0]?.message ?? 'Export validation failed.',
          errors: validation.errors,
        })
      } catch (cause: unknown) {
        if (cause instanceof DOMException && cause.name === 'AbortError') return
        setState({
          ...initialState,
          status: 'failed',
          message: cause instanceof ApiClientError ? cause.message : 'Export validation failed.',
          errors: [
            {
              code: cause instanceof ApiClientError ? cause.code ?? 'EXPORT_VALIDATION_FAILED' : 'EXPORT_VALIDATION_FAILED',
              message: cause instanceof Error ? cause.message : 'Export validation failed.',
              target: {},
              recoverable: true,
            },
          ],
        })
      } finally {
        controllerRef.current = null
      }
    },
    [workspaceId],
  )

  const start = useCallback(
    async (request: TrelloExportRequest) => {
      if (!workspaceId) return
      controllerRef.current?.abort()
      const controller = new AbortController()
      controllerRef.current = controller
      setState((current) => ({
        ...current,
        status: 'streaming',
        events: [],
        message: 'Starting Trello export.',
        errors: [],
      }))

      try {
        await streamTrelloExport(workspaceId, request, {
          signal: controller.signal,
          onEvent: (event) => {
            setState((current) => {
              const next = { ...current, events: [...current.events, event] }
              if (!isExportPayload(event.payload)) return next
              const payload = event.payload
              const status = payload.status as ExportStatus | undefined

              if (payload.message) next.message = payload.message
              if (payload.board) next.board = payload.board
              if (payload.summary) next.summary = payload.summary
              if (payload.errors) next.errors = payload.errors

              if (event.event === 'export.completed') {
                next.status = status === 'partial_success' ? 'partial_success' : 'completed'
                next.message = status === 'partial_success' ? 'Export completed with some failed cards.' : 'Trello export completed.'
              }
              if (event.event === 'export.failed') {
                next.status = 'failed'
                next.message = payload.errors?.[0]?.message ?? 'Trello export failed.'
              }
              return next
            })
          },
        })
      } catch (cause: unknown) {
        if (cause instanceof DOMException && cause.name === 'AbortError') return
        setState((current) => ({
          ...current,
          status: 'failed',
          message: cause instanceof ApiClientError ? cause.message : 'Trello export failed.',
          errors: [
            {
              code: cause instanceof ApiClientError ? cause.code ?? 'EXPORT_FAILED' : 'EXPORT_FAILED',
              message: cause instanceof Error ? cause.message : 'Trello export failed.',
              target: {},
              recoverable: true,
            },
          ],
        }))
      } finally {
        controllerRef.current = null
      }
    },
    [workspaceId],
  )

  return {
    state,
    validate,
    start,
    reset,
    isBusy: state.status === 'validating' || state.status === 'streaming',
  }
}
