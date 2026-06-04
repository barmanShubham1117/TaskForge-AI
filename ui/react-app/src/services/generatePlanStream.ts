import { buildApiUrl } from './apiConfig'
import { streamSsePost } from './sseClient'
import type { GeneratePlanRequest } from '../types/api'
import type { StreamEventEnvelope } from '../types/streaming'

export interface GeneratePlanStreamOptions {
  transcript: string
  signal?: AbortSignal
  onEvent: (event: StreamEventEnvelope) => void
  onOpen?: () => void
}

export async function generatePlanStream({
  transcript,
  signal,
  onEvent,
  onOpen,
}: GeneratePlanStreamOptions): Promise<void> {
  const body: GeneratePlanRequest = { transcript }

  await streamSsePost({
    url: buildApiUrl('/generate-plan/stream'),
    body,
    signal,
    onEvent,
    onOpen,
  })
}
