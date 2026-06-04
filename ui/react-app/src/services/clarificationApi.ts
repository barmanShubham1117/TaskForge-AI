import { buildApiUrl } from './apiConfig'
import { ApiClientError } from './workspaceApi'
import type { ClarificationResponse, GeneratePlanRequest } from '../types/api'

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null

const isClarificationResponse = (value: unknown): value is ClarificationResponse => {
  if (!isRecord(value)) {
    return false
  }

  return (
    Array.isArray(value.missing_fields) &&
    value.missing_fields.every((field) => typeof field === 'string') &&
    Array.isArray(value.questions) &&
    value.questions.every(
      (question) =>
        isRecord(question) &&
        typeof question.field === 'string' &&
        typeof question.question === 'string',
    ) &&
    typeof value.has_gaps === 'boolean'
  )
}

const parseJson = async (response: Response): Promise<unknown> => {
  const text = await response.text()

  if (!text.trim()) {
    return null
  }

  return JSON.parse(text) as unknown
}

export async function analyzeClarification(
  request: GeneratePlanRequest,
  signal?: AbortSignal,
): Promise<ClarificationResponse> {
  const response = await fetch(buildApiUrl('/clarification'), {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(request),
    signal,
  })

  const payload = await parseJson(response)

  if (!response.ok) {
    const message = isRecord(payload) && typeof payload.message === 'string'
      ? payload.message
      : response.statusText || 'Clarification request failed.'
    const code = isRecord(payload) && typeof payload.code === 'string'
      ? payload.code
      : undefined

    throw new ApiClientError(message, response.status, code)
  }

  if (!isClarificationResponse(payload)) {
    throw new ApiClientError(
      'Response did not include valid clarification questions.',
      0,
      'INVALID_CLARIFICATION_RESPONSE',
    )
  }

  return payload
}
