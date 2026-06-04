const DEFAULT_API_BASE_URL = 'http://localhost:8000/api'

const trimTrailingSlashes = (value: string) => value.replace(/\/+$/, '')

export const API_BASE_URL = trimTrailingSlashes(
  import.meta.env.VITE_API_BASE_URL ?? DEFAULT_API_BASE_URL,
)

export const buildApiUrl = (path: string) => {
  const normalizedPath = path.startsWith('/') ? path : `/${path}`
  return `${API_BASE_URL}${normalizedPath}`
}

