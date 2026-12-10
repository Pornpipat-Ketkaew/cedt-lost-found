import { describe, expect, it, vi } from 'vitest'
import { parseDate, timeAgo } from './utils.js'

describe('parseDate', () => {
  it('treats a time without a timezone as UTC', () => {
    expect(parseDate('2026-12-08T10:00:00').toISOString()).toBe('2026-12-08T10:00:00.000Z')
  })
  it('keeps an explicit offset', () => {
    expect(parseDate('2026-12-08T17:00:00+07:00').toISOString()).toBe('2026-12-08T10:00:00.000Z')
  })
})

describe('timeAgo', () => {
  it('says how long ago, in words', () => {
    vi.useFakeTimers()
    vi.setSystemTime(new Date('2026-12-08T13:00:00Z'))
    expect(timeAgo('2026-12-08T10:00:00Z')).toBe('3 hours ago')
    expect(timeAgo('2026-12-08T12:59:30Z')).toBe('just now')
    expect(timeAgo('2026-12-07T13:00:00Z')).toBe('yesterday')
    vi.useRealTimers()
  })
})
