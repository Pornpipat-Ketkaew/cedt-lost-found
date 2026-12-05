// "3 hours ago", "2 days ago", ...
const UNITS = [
  ['year', 60 * 60 * 24 * 365],
  ['month', 60 * 60 * 24 * 30],
  ['week', 60 * 60 * 24 * 7],
  ['day', 60 * 60 * 24],
  ['hour', 60 * 60],
  ['minute', 60],
]
const formatter = new Intl.RelativeTimeFormat('en', { numeric: 'auto' })

// The API sends times in UTC. Old SQLite rows may lack the "Z", so add it.
export const parseDate = (value) => new Date(/[zZ]|[+-]\d\d:?\d\d$/.test(value) ? value : `${value}Z`)

export function timeAgo(value) {
  const seconds = (parseDate(value) - Date.now()) / 1000
  for (const [unit, size] of UNITS) {
    if (Math.abs(seconds) >= size) return formatter.format(Math.round(seconds / size), unit)
  }
  return 'just now'
}

export const fullDate = (value) =>
  parseDate(value).toLocaleString('en-GB', { dateStyle: 'medium', timeStyle: 'short' })
