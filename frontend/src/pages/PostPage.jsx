import { ArrowLeft, CircleCheck, Lock, Mail, MessageCircle, Pencil, ShieldCheck, Trash2 } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api.js'
import { useAuth } from '../auth.jsx'
import AuthImage from '../components/AuthImage.jsx'
import { ClaimStatusBadge, ReturnedBadge, TypeBadge } from '../components/Badges.jsx'
import { EmptyState, ErrorBox, Spinner } from '../components/Feedback.jsx'
import PhotoPicker from '../components/PhotoPicker.jsx'
import PostPhoto from '../components/PostPhoto.jsx'
import { categoryOf } from '../constants.js'
import { fullDate, timeAgo } from '../utils.js'

export default function PostPage() {
  const { id } = useParams()
  const { user, ready } = useAuth()
  const [post, setPost] = useState(null)
  const [error, setError] = useState('')

  const load = useCallback(() => {
    api(`/posts/${id}`)
      .then(setPost)
      .catch((err) => setError(err.status === 404 ? 'not-found' : err.message))
  }, [id])

  // Load again when the user logs in or out: the owner sees more.
  useEffect(() => {
    if (ready) load()
  }, [load, ready, user?.id])

  if (error === 'not-found') {
    return (
      <EmptyState title="This post doesn't exist">
        <p>It may have been deleted.</p>
        <Link to="/" className="btn btn-primary">Back to all items</Link>
      </EmptyState>
    )
  }
  if (!post) return error ? <ErrorBox>{error}</ErrorBox> : <Spinner />

  const category = categoryOf(post.category)
  const isFound = post.type === 'FOUND'

  return (
    <div className="post-page">
      <Link to="/" className="back-link">
        <ArrowLeft size={16} /> All items
      </Link>

      <div className="post-layout">
        <div className="post-media">
          <PostPhoto post={post} large />
        </div>

        <div className="post-info">
          <div className="badges">
            <TypeBadge type={post.type} />
            {post.status === 'returned' && <ReturnedBadge />}
            <span className="badge-muted">{category.label}</span>
          </div>
          <h1>{post.title}</h1>

          <dl className="facts">
            <dt>{isFound ? 'Found at' : 'Last seen at'}</dt>
            <dd>{post.place}</dd>
            {post.pickup_point && (
              <>
                <dt>Pick up at</dt>
                <dd>{post.pickup_point}</dd>
              </>
            )}
            <dt>Posted by</dt>
            <dd>{post.author.name}{post.author.role === 'staff' && <span className="staff-tag"><ShieldCheck size={12} /> Staff</span>}</dd>
            <dt>Posted</dt>
            <dd><time title={fullDate(post.created_at)}>{timeAgo(post.created_at)}</time></dd>
          </dl>

          <p className="description">{post.detail}</p>

          {post.status === 'returned' && (
            <div className="notice notice-success">
              <CircleCheck size={20} /> Returned to its owner{post.returned_at && ` ${timeAgo(post.returned_at)}`}.
            </div>
          )}

          {post.is_owner ? (
            <OwnerPanel post={post} onChange={load} />
          ) : (
            <ClaimPanel post={post} />
          )}
        </div>
      </div>
    </div>
  )
}

// ---------- What the person who posted sees ----------

function OwnerPanel({ post, onChange }) {
  const navigate = useNavigate()
  const [claims, setClaims] = useState(null)
  const [error, setError] = useState('')

  const loadClaims = useCallback(() => {
    api(`/posts/${post.id}/claims`).then(setClaims).catch((err) => setError(err.message))
  }, [post.id])
  useEffect(loadClaims, [loadClaims])

  const run = async (action) => {
    setError('')
    try {
      await action()
      onChange()
      loadClaims()
    } catch (err) {
      setError(err.message)
    }
  }

  const markReturned = () => run(() => api(`/posts/${post.id}/returned`, { method: 'PATCH' }))
  const remove = async () => {
    if (!window.confirm('Delete this post? This cannot be undone.')) return
    try {
      await api(`/posts/${post.id}`, { method: 'DELETE' })
      navigate('/me')
    } catch (err) {
      setError(err.message)
    }
  }
  const decide = (claim, decision) => {
    if (decision === 'approve' && !window.confirm(`Approve ${claim.claimer.name}'s claim? This closes the post and declines the other claims.`)) return
    run(() => api(`/claims/${claim.id}/${decision}`, { method: 'POST' }))
  }

  const isFound = post.type === 'FOUND'
  const open = post.status === 'open'

  return (
    <section className="panel">
      <div className="panel-head">
        <h2>Your post</h2>
        <div className="actions">
          <Link to={`/posts/${post.id}/edit`} className="btn btn-ghost btn-sm"><Pencil size={16} /> Edit</Link>
          {open && <button className="btn btn-ghost btn-sm" onClick={markReturned}><CircleCheck size={16} /> Mark as returned</button>}
          <button className="btn btn-danger btn-sm" onClick={remove}><Trash2 size={16} /> Delete</button>
        </div>
      </div>

      {post.secret_detail && (
        <div className="notice notice-secret">
          <Lock size={18} />
          <div>
            <strong>Secret detail · only you can see this</strong>
            <p>{post.secret_detail}</p>
            <small>Approve a claim only if the person describes this correctly.</small>
          </div>
        </div>
      )}

      <ErrorBox>{error}</ErrorBox>

      <h3>{isFound ? 'People who say it is theirs' : 'People who say they found it'}</h3>
      {claims === null ? (
        <Spinner />
      ) : claims.length === 0 ? (
        <p className="muted">No claims yet. We'll show them here.</p>
      ) : (
        <ul className="claims">
          {claims.map((claim) => (
            <li key={claim.id} className={`claim claim-${claim.status}`}>
              <div className="claim-head">
                <strong>{claim.claimer.name}</strong>
                <ClaimStatusBadge status={claim.status} />
              </div>
              <p className="claim-message">{claim.message}</p>
              {claim.has_proof_photo && <AuthImage path={`/claims/${claim.id}/photo`} alt={`Proof from ${claim.claimer.name}`} />}
              <Contact contact={claim.claimer_contact} />
              <small className="muted">{timeAgo(claim.created_at)}</small>
              {claim.status === 'pending' && open && (
                <div className="actions">
                  <button className="btn btn-primary btn-sm" onClick={() => decide(claim, 'approve')}>Approve</button>
                  <button className="btn btn-ghost btn-sm" onClick={() => decide(claim, 'reject')}>Decline</button>
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

// ---------- What everyone else sees ----------

function ClaimPanel({ post }) {
  const { user } = useAuth()
  const [myClaim, setMyClaim] = useState(undefined) // undefined = still loading
  const [message, setMessage] = useState('')
  const [photo, setPhoto] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const isFound = post.type === 'FOUND'

  const loadMine = useCallback(() => {
    if (!user) return Promise.resolve()
    return api('/me/claims')
      .then((claims) => setMyClaim(claims.find((c) => c.post_id === post.id) || null))
      .catch(() => setMyClaim(null))
  }, [user, post.id])
  useEffect(() => {
    if (user) loadMine()
  }, [user, loadMine])
  const shownClaim = user ? myClaim : null

  const submit = async (event) => {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      const claim = await api(`/posts/${post.id}/claims`, { method: 'POST', json: { message } })
      if (photo) {
        const data = new FormData()
        data.append('photo', photo)
        await api(`/claims/${claim.id}/photo`, { method: 'POST', form: data })
      }
      loadMine()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  const withdraw = async () => {
    if (!window.confirm('Withdraw your claim?')) return
    await api(`/claims/${myClaim.id}`, { method: 'DELETE' }).catch((err) => setError(err.message))
    loadMine()
  }

  if (shownClaim === undefined) return null

  if (shownClaim) {
    return (
      <section className="panel">
        <div className="panel-head">
          <h2>Your claim</h2>
          <ClaimStatusBadge status={shownClaim.status} />
        </div>
        <p className="claim-message">{shownClaim.message}</p>
        {shownClaim.status === 'pending' && (
          <>
            <p className="muted">{post.author.name} will check your message and reply here.</p>
            <button className="btn btn-ghost btn-sm" onClick={withdraw}>Withdraw claim</button>
          </>
        )}
        {shownClaim.status === 'approved' && (
          <div className="notice notice-success">
            <CircleCheck size={20} />
            <div>
              <strong>Approved. Contact {shownClaim.poster_contact.name} to {isFound ? 'pick it up' : 'return it'}.</strong>
              <Contact contact={shownClaim.poster_contact} />
              {isFound && <small>Bring your student ID when you pick it up.</small>}
            </div>
          </div>
        )}
        {shownClaim.status === 'rejected' && <p className="muted">{post.author.name} decided this was not a match.</p>}
        <ErrorBox>{error}</ErrorBox>
      </section>
    )
  }

  if (post.status === 'returned') return null

  if (!user) {
    return (
      <section className="panel center">
        <p>{isFound ? 'Is this yours?' : 'Have you seen it?'} Log in to contact {post.author.name}.</p>
        <Link to="/login" state={{ from: `/posts/${post.id}` }} className="btn btn-primary">Log in to claim</Link>
      </section>
    )
  }

  return (
    <section className="panel">
      <h2>{isFound ? 'Is this yours?' : 'Did you find it?'}</h2>
      <p className="muted">
        {isFound
          ? 'Describe something only the owner would know: what is inside, stickers, scratches, the lock screen…'
          : 'Tell the owner where you found it and where it is now.'}
      </p>
      <form onSubmit={submit} className="form">
        <textarea value={message} onChange={(e) => setMessage(e.target.value)} rows={4} required minLength={10} maxLength={1000}
          placeholder={isFound ? "It's mine! There's a cat sticker inside the flap." : 'I found it near the canteen, it is with me now.'} />
        <PhotoPicker file={photo} onChange={setPhoto} label={isFound ? 'Add a proof photo (optional)' : 'Add a photo (optional)'} />
        <small className="hint">Only {post.author.name} can see your message, photo and contact details.</small>
        <ErrorBox>{error}</ErrorBox>
        <button className="btn btn-primary" disabled={busy}>{busy ? 'Sending…' : isFound ? 'Send claim' : 'Send message'}</button>
      </form>
    </section>
  )
}

function Contact({ contact }) {
  return (
    <ul className="contact">
      <li><Mail size={15} /> <a href={`mailto:${contact.email}`}>{contact.email}</a></li>
      {contact.discord && <li><MessageCircle size={15} /> Discord: {contact.discord}</li>}
    </ul>
  )
}
