import { photoUrl } from '../api.js'
import { categoryOf } from '../constants.js'

// The post's photo, or a soft tile with the category icon when there is none.
export default function PostPhoto({ post, large = false }) {
  const { icon: Icon, label } = categoryOf(post.category)
  if (post.photo_url) {
    return <img className="post-photo" src={photoUrl(post.photo_url)} alt={post.title} loading="lazy" />
  }
  return (
    <div className={`post-photo placeholder placeholder-${post.type.toLowerCase()}`} aria-label={`${label}, no photo`}>
      <Icon size={large ? 72 : 40} strokeWidth={1.5} />
    </div>
  )
}
