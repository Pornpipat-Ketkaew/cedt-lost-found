import { photoUrl } from '../api.js'
import { categoryOf } from '../constants.js'

// The post's photo, or a plain grey tile that says there is no photo.
export default function PostPhoto({ post, large = false }) {
  const { icon: Icon, label } = categoryOf(post.category)
  if (post.photo_url) {
    return <img className="post-photo" src={photoUrl(post.photo_url)} alt={post.title} loading="lazy" />
  }
  return (
    <div className="post-photo placeholder" role="img" aria-label={`${label}, no photo`}>
      <Icon size={large ? 40 : 24} strokeWidth={1.5} aria-hidden="true" />
      <span>No photo</span>
    </div>
  )
}
