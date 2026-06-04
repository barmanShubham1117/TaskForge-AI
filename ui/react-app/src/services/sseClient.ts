import type { StreamEventEnvelope } from '../types/streaming'
import { isStreamEventEnvelope } from '../types/streaming'

export interface SseRequestOptions<TBody> {
  url: string
  body: TBody
  signal?: AbortSignal
  onEvent: (event: StreamEventEnvelope) => void
  onOpen?: () => void
}

export class SseClientError extends Error {
  code: 'STREAM_UNAVAILABLE' | 'STREAM_PARSE_ERROR' | 'NETWORK_ERROR'
  status?: number

  constructor(
    message: string,
    code: 'STREAM_UNAVAILABLE' | 'STREAM_PARSE_ERROR' | 'NETWORK_ERROR',
    status?: number,
  ) {
    super(message)
    this.name = 'SseClientError'
    this.code = code
    this.status = status
  }
}

interface ParsedFrame {
  eventName: string | null
  data: string
}

const parseFrame = (frame: string): ParsedFrame | null => {
  const lines = frame.split(/\r?\n/)
  const dataLines: string[] = []
  let eventName: string | null = null

  for (const line of lines) {
    if (!line || line.startsWith(':')) {
      continue
    }

    if (line.startsWith('event:')) {
      eventName = line.slice('event:'.length).trim()
      continue
    }

    if (line.startsWith('data:')) {
      dataLines.push(line.slice('data:'.length).trimStart())
    }
  }

  if (dataLines.length === 0) {
    return null
  }

  return {
    eventName,
    data: dataLines.join('\n'),
  }
}

const emitParsedFrame = (frame: string, onEvent: (event: StreamEventEnvelope) => void) => {
  const parsedFrame = parseFrame(frame)

  if (!parsedFrame) {
    return
  }

  let parsedData: unknown

  try {
    parsedData = JSON.parse(parsedFrame.data) as unknown
  } catch {
    throw new SseClientError('Unable to parse streaming event data.', 'STREAM_PARSE_ERROR')
  }

  if (!isStreamEventEnvelope(parsedData)) {
    throw new SseClientError('Streaming event failed validation.', 'STREAM_PARSE_ERROR')
  }

  onEvent(parsedData)
}

export async function streamSsePost<TBody>({
  url,
  body,
  signal,
  onEvent,
  onOpen,
}: SseRequestOptions<TBody>): Promise<void> {
  const response = await fetch(url, {
    method: 'POST',
    headers: {
      Accept: 'text/event-stream',
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(body),
    signal,
  })

  if (!response.ok) {
    throw new SseClientError(
      response.statusText || 'Streaming request failed.',
      'STREAM_UNAVAILABLE',
      response.status,
    )
  }

  if (!response.body) {
    throw new SseClientError('Streaming response did not include a readable body.', 'STREAM_UNAVAILABLE')
  }

  onOpen?.()

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  try {
    while (true) {
      const { done, value } = await reader.read()

      if (done) {
        break
      }

      buffer += decoder.decode(value, { stream: true })
      const frames = buffer.split(/\r?\n\r?\n/)
      buffer = frames.pop() ?? ''

      for (const frame of frames) {
        if (frame.trim()) {
          emitParsedFrame(frame, onEvent)
        }
      }
    }

    buffer += decoder.decode()

    if (buffer.trim()) {
      emitParsedFrame(buffer, onEvent)
    }
  } finally {
    reader.releaseLock()
  }
}
