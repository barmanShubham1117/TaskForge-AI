import { buildApiUrl } from '../apiConfig'
import type { Employee, EmployeeExtractResult } from '../../types/employee'

interface ApiEnvelope<T> {
  success: boolean
  data: T | null
  error?: unknown
}

export const extractEmployeeFromTranscript = async (transcript: string, existingEmployee?: Employee | null) => {
  const response = await fetch(buildApiUrl('/employees/extract'), {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      transcript,
      existing_employee: existingEmployee ?? null,
    }),
  })
  const payload = (await response.json()) as ApiEnvelope<EmployeeExtractResult>

  if (!response.ok || !payload.success || payload.data === null) {
    throw new Error(typeof payload.error === 'string' ? payload.error : 'Failed to extract employee details.')
  }

  return payload.data
}
