export type ApiFetchOptions = Omit<RequestInit, 'headers'> & {
  headers?: HeadersInit
  apiKey?: string | null
}

let cachedAuthToken: string | null = null

export function setAuthToken(token: string | null) {
  cachedAuthToken = token
}

function normalizeBaseUrl(value: string | undefined): string {
  if (!value) return ''
  return value.endsWith('/') ? value.slice(0, -1) : value
}

export function getApiBaseUrl(): string {
  return normalizeBaseUrl(import.meta.env.VITE_API_BASE_URL)
}

export function getAssetBaseUrl(): string {
  return normalizeBaseUrl(import.meta.env.VITE_ASSET_BASE_URL ?? import.meta.env.VITE_API_BASE_URL)
}

export function toApiUrl(path: string): string {
  if (path.startsWith('http://') || path.startsWith('https://') || path.startsWith('//')) {
    return path
  }
  const base = getApiBaseUrl()
  return base ? `${base}${path.startsWith('/') ? '' : '/'}${path}` : path
}

export function toAssetUrl(path: string): string {
  if (path.startsWith('http://') || path.startsWith('https://') || path.startsWith('//')) {
    return path
  }
  const base = getAssetBaseUrl()
  return base ? `${base}${path.startsWith('/') ? '' : '/'}${path}` : path
}


function getApiKey(explicitApiKey?: string | null): string | null {
  if (explicitApiKey !== undefined) return explicitApiKey
  const envKey = import.meta.env.VITE_API_KEY
  if (envKey) return String(envKey)

  // No hardcoded fallback - require explicit configuration
  return null
}

export interface ApiError {
  status: number
  message: string
  data?: any
}

export async function apiFetch(input: string, options: ApiFetchOptions & { timeout?: number } = {}) {
  const { headers, apiKey, timeout = 30000, ...rest } = options

  const controller = new AbortController()
  const id = setTimeout(() => controller.abort(), timeout)

  const resolvedHeaders = new Headers(headers)

  if (cachedAuthToken && !resolvedHeaders.has('Authorization')) {
    resolvedHeaders.set('Authorization', `Bearer ${cachedAuthToken}`)
  }

  const key = getApiKey(apiKey)
  if (key && !resolvedHeaders.has('X-API-Key')) {
    resolvedHeaders.set('X-API-Key', key)
  }

  try {
    const response = await fetch(toApiUrl(input), {
      ...rest,
      headers: resolvedHeaders,
      signal: controller.signal,
    })

    clearTimeout(id)

    if (!response.ok) {
      // Try to parse JSON error, fall back to text
      let errorData
      try {
        errorData = await response.json()
      } catch {
        errorData = { message: response.statusText }
      }

      const error: ApiError = {
        status: response.status,
        message: errorData.detail || errorData.message || 'API Error',
        data: errorData
      }
      throw error
    }

    return response
  } catch (error: any) {
    clearTimeout(id)

    // Handle Validation/API Errors re-thrown above
    if (error.status) {
      throw error
    }

    // Handle Timeout & Network Errors
    if (error.name === 'AbortError') {
      throw { status: 408, message: `Request timed out after ${timeout}ms` }
    }

    throw { status: 500, message: error.message || 'Network Error' }
  }
}
