import { Navigate, useLocation } from 'react-router-dom'
import { useAuth } from '../auth.jsx'
import { Spinner } from './Feedback.jsx'

// Wrap a page with this to send logged-out visitors to the login page first.
export default function RequireAuth({ children }) {
  const { user, ready } = useAuth()
  const location = useLocation()
  if (!ready) return <Spinner />
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />
  return children
}
