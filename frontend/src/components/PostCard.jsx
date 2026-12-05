import { Clock, MapPin } from 'lucide-react'
import { Link } from 'react-router-dom'
import { timeAgo } from '../utils.js'
import { ReturnedBadge, TypeBadge } from './Badges.jsx'
import PostPhoto from './PostPhoto.jsx'

export default function PostCard({ post, extra }) {
  return (
    <Link to={`/posts/${post.id}`} className={`card post-card ${post.status === 'returned' ? 'is-returned' : ''}`}>
      <div className="post-card-photo">
        <PostPhoto post={post} />
        <div className="post-card-badges">
          <TypeBadge type={post.type} />
          {post.status === 'returned' && <ReturnedBadge />}
        </div>
      </div>
      <div className="post-card-body">
        <h3>{post.title}</h3>
        <p className="meta">
          <MapPin size={14} /> {post.place}
        </p>
        <p className="meta">
          <Clock size={14} /> {timeAgo(post.created_at)} · {post.author.name}
        </p>
        {extra}
      </div>
    </Link>
  )
}
