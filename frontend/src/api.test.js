import { describe, expect, it, vi } from 'vitest'
import { api, ApiError, tokenStore } from './api.js'

const reply = (status, body) =>
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(body === undefined ? null : JSON.stringify(body), { status }))

describe('api()', () => {
  it('sends the saved login token', async () => {
    tokenStore.set('abc')
    const fetch = reply(200, { ok: true })
    await api('/auth/me')
    expect(fetch.mock.calls[0][1].headers.Authorization).toBe('Bearer abc')
  })

  it('turns a FastAPI error into its message', async () => {
    reply(429, { detail: 'Too many attempts. Please wait 15 minute(s) and try again.' })
    await expect(api('/auth/login')).rejects.toMatchObject({ status: 429, message: expect.stringContaining('Too many') })
  })

  it('names the field for validation errors', async () => {
    reply(422, { detail: [{ loc: ['body', 'student_id'], msg: 'String should match pattern' }] })
    await expect(api('/auth/register')).rejects.toThrow('student id: String should match pattern')
  })

  it('explains when the server cannot be reached', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new TypeError('Failed to fetch'))
    const error = await api('/posts').catch((e) => e)
    expect(error).toBeInstanceOf(ApiError)
    expect(error.status).toBe(0)
  })

  it('adds only filled query parameters', async () => {
    const fetch = reply(200, { items: [] })
    await api('/posts', { query: { q: 'wallet', type: '', category: null } })
    expect(String(fetch.mock.calls[0][0])).toMatch(/\/posts\?q=wallet$/)
  })
})
