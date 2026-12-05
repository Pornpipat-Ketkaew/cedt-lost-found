import { CircleCheck, Hourglass, X } from 'lucide-react'

export function TypeBadge({ type }) {
  return <span className={`badge badge-${type.toLowerCase()}`}>{type === 'LOST' ? 'Lost' : 'Found'}</span>
}

export function ReturnedBadge() {
  return (
    <span className="badge badge-returned">
      <CircleCheck size={14} /> Returned
    </span>
  )
}

const CLAIM_STATUS = {
  pending: { label: 'Waiting for reply', icon: Hourglass },
  approved: { label: 'Approved', icon: CircleCheck },
  rejected: { label: 'Not approved', icon: X },
}

export function ClaimStatusBadge({ status }) {
  const { label, icon: Icon } = CLAIM_STATUS[status]
  return (
    <span className={`badge badge-claim-${status}`}>
      <Icon size={14} /> {label}
    </span>
  )
}
