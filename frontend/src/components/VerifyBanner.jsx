import { MailCheck } from 'lucide-react'
import { Link, useLocation } from 'react-router-dom'
import { useAuth } from '../auth.jsx'

// Reminds a logged-in user who hasn't confirmed their email yet.
export default function VerifyBanner() {
  const { user } = useAuth()
  const { pathname } = useLocation()
  if (!user?.needs_verification || pathname === '/verify') return null
  return (
    <div className="notice" role="status">
      <MailCheck size={18} />
      <p>
        Please verify your email to post items and send claims.{' '}
        <Link to="/verify">Enter your code</Link>
      </p>
    </div>
  )
}
