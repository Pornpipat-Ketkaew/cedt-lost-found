import { LoaderCircle } from 'lucide-react'
import { useEffect, useState } from 'react'

// Free hosting puts the server to sleep when nobody uses it. The first
// request then takes up to a minute, so tell people why they're waiting.
function useSlow(ms = 4000) {
  const [slow, setSlow] = useState(false)
  useEffect(() => {
    const timer = setTimeout(() => setSlow(true), ms)
    return () => clearTimeout(timer)
  }, [ms])
  return slow
}

const WAKING_UP = 'The server is waking up. This can take up to a minute the first time.'

export function Spinner({ label = 'Loading…' }) {
  const slow = useSlow()
  return (
    <div className="spinner" role="status">
      <div className="spinner-row">
        <LoaderCircle className="spin" size={20} /> {label}
      </div>
      {slow && <small>{WAKING_UP}</small>}
    </div>
  )
}

// Grey boxes in the shape of the item grid, shown while the list loads.
// The page keeps its layout, so nothing jumps when the items arrive.
export function SkeletonGrid({ count = 8 }) {
  const slow = useSlow()
  return (
    <div role="status" aria-label="Loading items">
      {slow && <p className="hint" style={{ marginBottom: 16 }}>{WAKING_UP}</p>}
      <div className="grid" aria-hidden="true">
        {Array.from({ length: count }, (_, i) => (
          <div className="skeleton-card" key={i}>
            <div className="sk-photo" />
            <div className="sk-line" />
            <div className="sk-line short" />
          </div>
        ))}
      </div>
    </div>
  )
}

export function ErrorBox({ children }) {
  return children ? (
    <div className="error-box" role="alert">
      {children}
    </div>
  ) : null
}

export function EmptyState({ title, children }) {
  return (
    <div className="empty">
      <h3>{title}</h3>
      {children}
    </div>
  )
}
