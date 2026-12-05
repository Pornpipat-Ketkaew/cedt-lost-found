import { LoaderCircle } from 'lucide-react'
import { useEffect, useState } from 'react'

export function Spinner({ label = 'Loading…' }) {
  // Free hosting puts the server to sleep when nobody uses it. The first
  // request then takes up to a minute, so tell people why they're waiting.
  const [slow, setSlow] = useState(false)
  useEffect(() => {
    const timer = setTimeout(() => setSlow(true), 4000)
    return () => clearTimeout(timer)
  }, [])

  return (
    <div className="spinner" role="status">
      <div className="spinner-row">
        <LoaderCircle className="spin" size={22} /> {label}
      </div>
      {slow && <small>The server is waking up. This can take up to a minute the first time.</small>}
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

export function EmptyState({ icon: Icon, title, children }) {
  return (
    <div className="empty">
      {Icon && <Icon size={40} strokeWidth={1.5} />}
      <h3>{title}</h3>
      {children}
    </div>
  )
}
