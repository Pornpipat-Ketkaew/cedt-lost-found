import { CircleHelp } from 'lucide-react'
import { Link } from 'react-router-dom'
import { EmptyState } from '../components/Feedback.jsx'

export default function NotFound() {
  return (
    <EmptyState icon={CircleHelp} title="This page got lost too">
      <p>We couldn't find what you were looking for.</p>
      <Link to="/" className="btn btn-primary">Back to all items</Link>
    </EmptyState>
  )
}
