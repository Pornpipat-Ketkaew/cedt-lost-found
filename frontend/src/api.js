// Every call to the backend goes through this file.
// It adds the login token, turns JSON into objects, and turns errors into
// one readable message, so the pages don't have to repeat that work.

export const API_URL = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000').replace(/\/$/, '')

const TOKEN_KEY = 'lostfound.token'

export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (token) => localStorage.setItem(TOKEN_KEY, token),
  clear: () => localStorage.removeItem(TOKEN_KEY),
}

export class ApiError extends Error {
  constructor(status, message) {
    super(message)
    this.status = status
  }
}

// FastAPI errors look like {"detail": "..."} or, for bad input,
// {"detail": [{"loc": [..., "title"], "msg": "..."}]}. Make both readable.
function errorMessage(body, status) {
  const detail = body?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail) && detail.length) {
    const first = detail[0]
    const field = first.loc?.at(-1)
    const message = first.msg?.replace(/^Value error, /, '')
    return typeof field === 'string' && field !== 'body' ? `${field.replace('_', ' ')}: ${message}` : message
  }
  return status >= 500 ? 'Something went wrong on the server. Please try again.' : `Request failed (${status})`
}

export async function api(path, { method = 'GET', json, form, query } = {}) {
  const url = new URL(API_URL + path)
  for (const [key, value] of Object.entries(query || {})) {
    if (value !== undefined && value !== null && value !== '') url.searchParams.set(key, value)
  }

  const headers = {}
  const token = tokenStore.get()
  if (token) headers.Authorization = `Bearer ${token}`

  let body
  if (json !== undefined) {
    headers['Content-Type'] = 'application/json'
    body = JSON.stringify(json)
  } else if (form) {
    body = form // FormData: the browser sets the Content-Type itself
  }

  let response
  try {
    response = await fetch(url, { method, headers, body })
  } catch {
    throw new ApiError(0, "Can't reach the server. Is the backend running?")
  }

  if (response.status === 204) return null
  const data = await response.json().catch(() => null)
  if (!response.ok) throw new ApiError(response.status, errorMessage(data, response.status))
  return data
}

// Public post photos are plain URLs; proof photos need the token (see AuthImage).
export const photoUrl = (path) => (path ? API_URL + path : null)
