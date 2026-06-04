export type AvailabilityLevel = 'High' | 'Medium' | 'Low'

export interface Employee {
  id: string
  name: string
  designation: string
  experience_years: number
  availability: AvailabilityLevel
  skills: string[]
  additional_info: string
}

export interface EmployeePayload {
  name: string
  designation: string
  experience_years: number
  availability: AvailabilityLevel
  skills: string[]
  additional_info?: string
}

export interface EmployeeExtractResult {
  name: string | null
  designation: string | null
  experience_years: number | null
  availability: AvailabilityLevel | null
  skills: string[]
  additional_info: string
}
