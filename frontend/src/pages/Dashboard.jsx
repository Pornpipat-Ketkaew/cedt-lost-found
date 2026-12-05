import { Inbox } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../api.js'
import { useAuth } from '../auth.jsx'
import { ClaimStatusBadge, TypeBadge } from '../components/Badges.jsx'
import { EmptyState, ErrorBox, Spinner } from '../components/Feedback.jsx'
import PostCard from '../components/PostCard.jsx'
import { timeAgo } from '../utils.js'

export default function Dashboard() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [tab, setTab] = useState('posts')
  const [posts, setPosts] = useState(null)
  const [claims, setClaims] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    // Load both lists at the same time.
    Promise.all([api('/me/posts'), api('/me/claims')])
      .then(([myPosts, myClaims]) => {
        setPosts(myPosts)
        setClaims(myClaims)
      })
      .catch((err) => setError(err.message))
  }, [])

  if (error) return <ErrorBox>{error}</ErrorBox>
  if (!posts) return <Spinner />

  const deleteAccount = async () => {
    if (!window.confirm('Delete your account? Your posts, claims and photos will be removed for good.')) return
    try {
      await api('/auth/me', { method: 'DELETE' })
      logout()
      navigate('/')
    } catch (err) {
      setError(err.message)
    }
  }

  const waiting = posts.filter((p) => p.status === 'open' && p.claim_count > 0).length

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Hi, {user.name} 👋</h1>
          <p className="muted">{user.email}{user.role === 'staff' && ' · Staff'}</p>
        </div>
        <Link to="/new" className="btn btn-primary">New post</Link>
      </div>

      <div className="tabs" role="tablist">
        <button role="tab" aria-selected={tab === 'posts'} className={tab === 'posts' ? 'active' : ''} onClick={() => setTab('posts')}>
          My posts <span className="count">{posts.length}</span>
        </button>
        <button role="tab" aria-selected={tab === 'claims'} className={tab === 'claims' ? 'active' : ''} onClick={() => setTab('claims')}>
          My claims <span className="count">{claims.length}</span>
        </button>
      </div>

      {tab === 'posts' &&
        (posts.length === 0 ? (
          <EmptyState icon={Inbox} title="You haven't posted anything yet">
            <Link to="/new" className="btn btn-primary">Post a lost or found item</Link>
          </EmptyState>
        ) : (
          <>
            {waiting > 0 && (
              <p className="notice notice-info">
                {waiting} of your posts {waiting === 1 ? 'has' : 'have'} claims to review.
              </p>
            )}
            <div className="grid">
              {posts.map((post) => (
                <PostCard key={post.id} post={post}
                  extra={post.claim_count > 0 && <span className="claim-count">{post.claim_count} {post.claim_count === 1 ? 'claim' : 'claims'}</span>} />
              ))}
            </div>
          </>
        ))}

      {tab === 'claims' &&
        (claims.length === 0 ? (
          <EmptyState icon={Inbox} title="No claims yet">
            <p>When you claim an item, you can follow it here.</p>
          </EmptyState>
        ) : (
          <ul className="claim-list">
            {claims.map((claim) => (
              <li key={claim.id}>
                <Link to={`/posts/${claim.post.id}`} className="card claim-row">
                  <div>
                    <div className="badges">
                      <TypeBadge type={claim.post.type} />
                      <ClaimStatusBadge status={claim.status} />
                    </div>
                    <strong>{claim.post.title}</strong>
                    <small className="muted">Sent {timeAgo(claim.created_at)} · {claim.post.place}</small>
                  </div>
                  {claim.status === 'approved' && <span className="muted">Contact: {claim.poster_contact.email}</span>}
                </Link>
              </li>
            ))}
          </ul>
        ))}

      <section className="danger-zone">
        <h3>Delete account</h3>
        <p className="muted">Removes your account, posts, claims and photos. This cannot be undone.</p>
        <button className="btn btn-danger btn-sm" onClick={deleteAccount}>Delete my account</button>
      </section>
    </>
  )
}
