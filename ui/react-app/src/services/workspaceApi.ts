import { buildApiUrl } from './apiConfig'
import type {
  ApiErrorResponse,
  GeneratePlanRequest,
  GeneratePlanResponse,
  GetWorkspaceResponse,
  ListWorkspacesResponse,
  WorkspaceSummary,
} from '../types/api'
import { isWorkspaceState } from '../types/streaming'

export class ApiClientError extends Error {
  status: number
  code?: string

  constructor(message: string, status: number, code?: string) {
    super(message)
    this.name = 'ApiClientError'
    this.status = status
    this.code = code
  }
}

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null

const isApiErrorResponse = (value: unknown): value is ApiErrorResponse =>
  isRecord(value) && typeof value.message === 'string'

const parseJson = async (response: Response): Promise<unknown> => {
  const text = await response.text()

  if (!text.trim()) {
    return null
  }

  return JSON.parse(text) as unknown
}

const parseError = async (response: Response): Promise<ApiClientError> => {
  try {
    const data = await parseJson(response)

    if (isApiErrorResponse(data)) {
      return new ApiClientError(data.message, response.status, data.code ?? data.error)
    }
  } catch {
    return new ApiClientError(response.statusText || 'Request failed', response.status)
  }

  return new ApiClientError(response.statusText || 'Request failed', response.status)
}

const assertWorkspaceResponse = (value: unknown): GeneratePlanResponse => {
  if (!isRecord(value) || !isWorkspaceState(value.workspace)) {
    throw new ApiClientError('Response did not include a valid workspace.', 0, 'INVALID_WORKSPACE_RESPONSE')
  }

  return { workspace: value.workspace }
}

const isWorkspaceSummary = (value: unknown): value is WorkspaceSummary =>
  isRecord(value) &&
  typeof value.workspace_id === 'string' &&
  (value.workspace_name === null || typeof value.workspace_name === 'string') &&
  typeof value.project_name === 'string' &&
  (value.created_at === null || typeof value.created_at === 'string') &&
  (value.updated_at === null || typeof value.updated_at === 'string') &&
  typeof value.status_phase === 'string' &&
  typeof value.sprint_count === 'number' &&
  typeof value.task_count === 'number' &&
  typeof value.warning_count === 'number'

const assertListWorkspacesResponse = (value: unknown): ListWorkspacesResponse => {
  if (
    !isRecord(value) ||
    !Array.isArray(value.workspaces) ||
    !value.workspaces.every(isWorkspaceSummary) ||
    typeof value.total !== 'number'
  ) {
    throw new ApiClientError(
      'Response did not include valid workspace summaries.',
      0,
      'INVALID_WORKSPACE_LIST_RESPONSE',
    )
  }

  return { workspaces: value.workspaces, total: value.total }
}

export async function generatePlan(
  request: GeneratePlanRequest,
  signal?: AbortSignal,
): Promise<GeneratePlanResponse> {
  const response = await fetch(buildApiUrl('/generate-plan'), {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(request),
    signal,
  })

  if (!response.ok) {
    throw await parseError(response)
  }

  return assertWorkspaceResponse(await parseJson(response))
}

export async function getWorkspace(
  workspaceId: string,
  signal?: AbortSignal,
): Promise<GetWorkspaceResponse> {
  const response = await fetch(buildApiUrl(`/workspace/${encodeURIComponent(workspaceId)}`), {
    method: 'GET',
    signal,
  })

  if (!response.ok) {
    throw await parseError(response)
  }

  return assertWorkspaceResponse(await parseJson(response))
}

export async function listWorkspaces(signal?: AbortSignal): Promise<ListWorkspacesResponse> {
  const response = await fetch(buildApiUrl('/workspaces'), {
    method: 'GET',
    signal,
  })

  if (!response.ok) {
    throw await parseError(response)
  }

  return assertListWorkspacesResponse(await parseJson(response))
}
