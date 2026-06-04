import { buildApiUrl } from './apiConfig'
import { streamSsePost } from './sseClient'
import { ApiClientError } from './workspaceApi'
import type {
  ExportApiResponse,
  ExportError,
  ExportValidationResponse,
  TrelloExportRequest,
} from '../types/export'
import type { StreamEventEnvelope } from '../types/streaming'

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null

const parseJson = async (response: Response): Promise<unknown> => {
  const text = await response.text()
  return text.trim() ? (JSON.parse(text) as unknown) : null
}

const isExportError = (value: unknown): value is ExportError =>
  isRecord(value) &&
  typeof value.code === 'string' &&
  typeof value.message === 'string' &&
  isRecord(value.target) &&
  typeof value.recoverable === 'boolean'

const toApiClientError = (data: unknown, status: number, fallbackMessage: string) => {
  if (isRecord(data) && Array.isArray(data.errors) && isExportError(data.errors[0])) {
    return new ApiClientError(data.errors[0].message, status, data.errors[0].code)
  }
  return new ApiClientError(fallbackMessage || 'Export request failed.', status)
}

const assertValidationResponse = (value: unknown): ExportValidationResponse => {
  if (
    !isRecord(value) ||
    typeof value.success !== 'boolean' ||
    !(value.data === null || isRecord(value.data)) ||
    !Array.isArray(value.warnings) ||
    !Array.isArray(value.errors) ||
    !isRecord(value.metadata)
  ) {
    throw new ApiClientError('Invalid export validation response.', 0, 'INVALID_EXPORT_VALIDATION_RESPONSE')
  }
  return value as unknown as ExportValidationResponse
}

const assertExportResponse = (value: unknown): ExportApiResponse => {
  if (
    !isRecord(value) ||
    typeof value.success !== 'boolean' ||
    !(value.data === null || isRecord(value.data)) ||
    !Array.isArray(value.warnings) ||
    !Array.isArray(value.errors) ||
    !isRecord(value.metadata)
  ) {
    throw new ApiClientError('Invalid export response.', 0, 'INVALID_EXPORT_RESPONSE')
  }
  return value as unknown as ExportApiResponse
}

export async function validateTrelloExport(
  workspaceId: string,
  request: TrelloExportRequest,
  signal?: AbortSignal,
): Promise<ExportValidationResponse> {
  const response = await fetch(
    buildApiUrl(`/workspace/${encodeURIComponent(workspaceId)}/export/trello/validate`),
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ...request, validate_credentials: true }),
      signal,
    },
  )
  const data = await parseJson(response)
  if (!response.ok) {
    throw toApiClientError(data, response.status, response.statusText || 'Export validation failed.')
  }
  return assertValidationResponse(data)
}

export async function exportTrello(
  workspaceId: string,
  request: TrelloExportRequest,
  signal?: AbortSignal,
): Promise<ExportApiResponse> {
  const response = await fetch(
    buildApiUrl(`/workspace/${encodeURIComponent(workspaceId)}/export/trello`),
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(request),
      signal,
    },
  )
  const data = await parseJson(response)
  if (!response.ok) {
    throw toApiClientError(data, response.status, response.statusText || 'Export failed.')
  }
  return assertExportResponse(data)
}

export function streamTrelloExport(
  workspaceId: string,
  request: TrelloExportRequest,
  options: {
    signal?: AbortSignal
    onEvent: (event: StreamEventEnvelope) => void
    onOpen?: () => void
  },
): Promise<void> {
  return streamSsePost({
    url: buildApiUrl(`/workspace/${encodeURIComponent(workspaceId)}/export/trello/stream`),
    body: request,
    signal: options.signal,
    onEvent: options.onEvent,
    onOpen: options.onOpen,
  })
}
