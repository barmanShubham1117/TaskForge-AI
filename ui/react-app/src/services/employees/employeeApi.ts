import { buildApiUrl } from '../apiConfig'
import type { Employee, EmployeePayload } from '../../types/employee'

interface ApiEnvelope<T> {
  success: boolean
  data: T | null
  error?: unknown
  errors?: unknown[]
}

const parseJson = async (response: Response): Promise<unknown> => {
  const text = await response.text()
  return text.trim() ? (JSON.parse(text) as unknown) : null
}

const getErrorMessage = (value: unknown, fallback: string) => {
  if (typeof value === 'string') return value
  if (Array.isArray(value) && value.length > 0) return getErrorMessage(value[0], fallback)
  if (typeof value === 'object' && value !== null && 'msg' in value) {
    const message = (value as { msg?: unknown }).msg
    if (typeof message === 'string') return message
  }
  return fallback
}

const request = async <T>(path: string, init?: RequestInit): Promise<T> => {
  const response = await fetch(buildApiUrl(path), {
    headers: {
      'Content-Type': 'application/json',
      ...init?.headers,
    },
    ...init,
  })
  const payload = (await parseJson(response)) as ApiEnvelope<T> | null

  if (!response.ok || !payload?.success || payload.data === null) {
    throw new Error(getErrorMessage(payload?.error ?? payload?.errors, response.statusText || 'Request failed'))
  }

  return payload.data
}

const toEmployeePayload = (employee: EmployeePayload): EmployeePayload => {
  const payload: EmployeePayload = {
    name: employee.name,
    designation: employee.designation,
    experience_years: employee.experience_years,
    availability: employee.availability,
    skills: employee.skills,
  }

  if (typeof employee.additional_info === 'string') {
    payload.additional_info = employee.additional_info
  }

  return payload
}

export const listEmployees = async (signal?: AbortSignal) => {
  const data = await request<{ employees: Employee[]; total: number }>('/employees', { signal })
  return data.employees
}

export const createEmployee = async (employee: EmployeePayload) => {
  const data = await request<{ employee: Employee }>('/employees', {
    method: 'POST',
    body: JSON.stringify(toEmployeePayload(employee)),
  })
  return data.employee
}

export const updateEmployee = async (employeeId: string, employee: EmployeePayload) => {
  const data = await request<{ employee: Employee }>(`/employees/${encodeURIComponent(employeeId)}`, {
    method: 'PUT',
    body: JSON.stringify(toEmployeePayload(employee)),
  })
  return data.employee
}

export const deleteEmployee = async (employeeId: string) => {
  await request<{ id: string }>(`/employees/${encodeURIComponent(employeeId)}`, {
    method: 'DELETE',
  })
}
