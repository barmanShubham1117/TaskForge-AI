import { buildApiUrl } from './apiConfig'
import { ApiClientError } from './workspaceApi'
import type {
  ApplyRepairRequest,
  ApplyRepairResponse,
  ListRepairCandidatesResponse,
  RepairCandidate,
  RepairTarget,
  RepairType,
} from '../types/repair'
import { isWorkspaceState } from '../types/streaming'

const repairTypes: RepairType[] = [
  'RERANK_ASSIGNMENT',
  'REBALANCE_SPRINT',
  'REPAIR_DEPENDENCIES',
  'ADD_QA_OWNERSHIP',
  'MARK_REVIEW_REQUIRED',
]

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null

const parseJson = async (response: Response): Promise<unknown> => {
  const text = await response.text()
  return text.trim() ? (JSON.parse(text) as unknown) : null
}

const toApiClientError = (
  data: unknown,
  status: number,
  fallbackMessage: string,
): ApiClientError => {
  if (isRecord(data) && Array.isArray(data.errors) && isRecord(data.errors[0])) {
    const firstError = data.errors[0]
    return new ApiClientError(
      typeof firstError.message === 'string' ? firstError.message : fallbackMessage,
      status,
      typeof firstError.code === 'string' ? firstError.code : undefined,
    )
  }

  return new ApiClientError(fallbackMessage || 'Repair request failed', status)
}

const isRepairType = (value: unknown): value is RepairType =>
  typeof value === 'string' && repairTypes.includes(value as RepairType)

const isRepairTarget = (value: unknown): value is RepairTarget => isRecord(value)

const isRepairCandidate = (value: unknown): value is RepairCandidate =>
  isRecord(value) &&
  typeof value.repair_id === 'string' &&
  isRepairType(value.repair_type) &&
  (value.severity === 'info' || value.severity === 'warning' || value.severity === 'critical') &&
  isRepairTarget(value.target) &&
  Array.isArray(value.triggered_by) &&
  value.triggered_by.every((item) => typeof item === 'string') &&
  typeof value.title === 'string' &&
  typeof value.summary === 'string' &&
  isRecord(value.estimated_impact) &&
  typeof value.requires_confirmation === 'boolean'

const assertListRepairCandidatesResponse = (value: unknown): ListRepairCandidatesResponse => {
  if (
    !isRecord(value) ||
    typeof value.success !== 'boolean' ||
    typeof value.workspace_id !== 'string' ||
    !Array.isArray(value.repairs) ||
    !value.repairs.every(isRepairCandidate) ||
    !Array.isArray(value.warnings) ||
    !Array.isArray(value.errors) ||
    !isRecord(value.metadata)
  ) {
    throw new ApiClientError(
      'Response did not include valid repair candidates.',
      0,
      'INVALID_REPAIR_CANDIDATES_RESPONSE',
    )
  }

  return value as unknown as ListRepairCandidatesResponse
}

const assertApplyRepairResponse = (value: unknown): ApplyRepairResponse => {
  if (
    !isRecord(value) ||
    typeof value.success !== 'boolean' ||
    !(value.workspace === null || isWorkspaceState(value.workspace)) ||
    !Array.isArray(value.warnings) ||
    !Array.isArray(value.errors) ||
    !isRecord(value.metadata)
  ) {
    throw new ApiClientError(
      'Response did not include a valid repair result.',
      0,
      'INVALID_APPLY_REPAIR_RESPONSE',
    )
  }

  return value as unknown as ApplyRepairResponse
}

export async function listRepairCandidates(
  workspaceId: string,
  signal?: AbortSignal,
): Promise<ListRepairCandidatesResponse> {
  const response = await fetch(buildApiUrl(`/workspace/${encodeURIComponent(workspaceId)}/repairs`), {
    method: 'GET',
    signal,
  })

  if (!response.ok) {
    throw toApiClientError(
      await parseJson(response),
      response.status,
      response.statusText || 'Repair request failed',
    )
  }

  return assertListRepairCandidatesResponse(await parseJson(response))
}

export async function applyRepair(
  workspaceId: string,
  request: ApplyRepairRequest,
  signal?: AbortSignal,
): Promise<ApplyRepairResponse> {
  const response = await fetch(buildApiUrl(`/workspace/${encodeURIComponent(workspaceId)}/repair`), {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(request),
    signal,
  })

  const data = await parseJson(response)

  if (!response.ok) {
    throw toApiClientError(data, response.status, response.statusText || 'Repair request failed')
  }

  return assertApplyRepairResponse(data)
}
