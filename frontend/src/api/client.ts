/**
 * Typed client for the Django API.
 *
 * - Same origin as the API, so the session cookie is sent automatically.
 * - Unsafe methods send the CSRF token from the `csrftoken` cookie.
 * - Errors use the shared format `{ detail, fields }` and are thrown as ApiError.
 * - A 401/403 calls the handler registered with onUnauthorized, which re-checks the session.
 */

const GENERIC_ERROR = 'Something went wrong. Please try again.'
const NETWORK_ERROR = "Can't reach Ghost Riders. Check your connection and try again."

interface ApiErrorBody {
  detail?: string
  fields?: Record<string, string[]>
}

export class ApiError extends Error {
  readonly status: number
  readonly fields: Record<string, string[]>

  constructor(status: number, body: ApiErrorBody) {
    super(body.detail || GENERIC_ERROR)
    this.name = 'ApiError'
    this.status = status
    this.fields = body.fields ?? {}
  }
}

export function errorMessage(error: unknown): string {
  return error instanceof ApiError ? error.message : GENERIC_ERROR
}

export function fieldErrors(error: unknown): Record<string, string[]> {
  return error instanceof ApiError ? error.fields : {}
}

let unauthorizedHandler: (() => void) | null = null

export function onUnauthorized(handler: () => void): void {
  unauthorizedHandler = handler
}

function readCookie(name: string): string | null {
  const prefix = `${name}=`
  const entry = document.cookie.split('; ').find((part) => part.startsWith(prefix))
  return entry ? decodeURIComponent(entry.slice(prefix.length)) : null
}

async function csrfToken(): Promise<string> {
  let token = readCookie('csrftoken')
  if (!token) {
    await fetch('/api/auth/csrf/', { credentials: 'same-origin' })
    token = readCookie('csrftoken')
  }
  return token ?? ''
}

type Method = 'GET' | 'POST' | 'PATCH' | 'DELETE'

interface RequestOptions {
  /** Don't trigger the login redirect on 401 (used to check whether someone is logged in). */
  silentAuth?: boolean
}

async function request<T>(
  method: Method,
  path: string,
  body?: unknown,
  options: RequestOptions = {},
): Promise<T> {
  const headers: Record<string, string> = { Accept: 'application/json' }
  if (method !== 'GET') headers['X-CSRFToken'] = await csrfToken()
  if (body !== undefined) headers['Content-Type'] = 'application/json'

  let response: Response
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers,
      credentials: 'same-origin',
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch {
    throw new ApiError(0, { detail: NETWORK_ERROR })
  }

  if (response.status === 204) return undefined as T
  const data: unknown = await response.json().catch(() => ({}))

  if (!response.ok) {
    // With session auth, DRF answers "not logged in" with 403 (no WWW-Authenticate header),
    // so both codes ask the handler to re-check the session.
    if ((response.status === 401 || response.status === 403) && !options.silentAuth) {
      unauthorizedHandler?.()
    }
    throw new ApiError(response.status, (data ?? {}) as ApiErrorBody)
  }
  return data as T
}

export const api = {
  get: <T>(path: string, options?: RequestOptions) => request<T>('GET', path, undefined, options),
  post: <T>(path: string, body: unknown = {}) => request<T>('POST', path, body),
  patch: <T>(path: string, body: unknown) => request<T>('PATCH', path, body),
  delete: (path: string, body?: unknown) => request<void>('DELETE', path, body),
}
