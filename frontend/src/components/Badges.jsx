import { CircleCheck, Hourglass, X } from 'lucide-react'

// Small text labels with a coloured dot (see .status in styles.css).
export function TypeBadge({ type }) {
  return <span className={`status status-${type.toLowerCase()}`}>{type === 'LOST' ? 'Lost' : 'Found'}</span>
}

export function ReturnedBadge() {
  return <span className="status status-returned">Returned</span>
}

const CLAIM_STATUS = {
  pending: { label: 'Waiting for reply', icon: Hourglass },
  approved: { label: 'Approved', icon: CircleCheck },
  rejected: { label: 'Not approved', icon: X },
}

export function ClaimStatusBadge({ status }) {
  const { label, icon: Icon } = CLAIM_STATUS[status]
  return (
    <span className={`claim-status claim-status-${status}`}>
      <Icon size={14} /> {label}
    </span>
  )
}
