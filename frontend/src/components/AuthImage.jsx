import { useEffect, useState } from 'react'
import { API_URL, tokenStore } from '../api.js'

// Proof photos are private, so a plain <img src> can't load them:
// we fetch them with the login token and show the result.
export default function AuthImage({ path, alt }) {
  const [src, setSrc] = useState(null)

  useEffect(() => {
    let url
    fetch(API_URL + path, { headers: { Authorization: `Bearer ${tokenStore.get()}` } })
      .then((response) => (response.ok ? response.blob() : null))
      .then((blob) => {
        if (blob) setSrc((url = URL.createObjectURL(blob)))
      })
    return () => url && URL.revokeObjectURL(url)
  }, [path])

  return src ? (
    <a href={src} target="_blank" rel="noreferrer">
      <img className="proof-photo" src={src} alt={alt} />
    </a>
  ) : null
}
