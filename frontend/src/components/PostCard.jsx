import { Link } from 'react-router-dom'
import { timeAgo } from '../utils.js'
import { ReturnedBadge, TypeBadge } from './Badges.jsx'
import PostPhoto from './PostPhoto.jsx'

export default function PostCard({ post, extra }) {
  return (
    <Link to={`/posts/${post.id}`} className={`post-card ${post.status === 'returned' ? 'is-returned' : ''}`}>
      <div className="post-card-photo">
        <PostPhoto post={post} />
      </div>
      <div className="post-card-body">
        <div className="badges" style={{ marginBottom: 2 }}>
          {post.status === 'returned' ? <ReturnedBadge /> : <TypeBadge type={post.type} />}
        </div>
        <h3>{post.title}</h3>
        <p className="meta">{post.place}</p>
        <p className="meta">{timeAgo(post.created_at)} · {post.author.name}</p>
        {extra}
      </div>
    </Link>
  )
}
