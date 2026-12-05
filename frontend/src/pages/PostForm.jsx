// One form for both "New post" (/new) and "Edit post" (/posts/:id/edit).
import { HandHeart, Lock, Megaphone } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { api, photoUrl } from '../api.js'
import { ErrorBox, Spinner } from '../components/Feedback.jsx'
import PhotoPicker from '../components/PhotoPicker.jsx'
import { CATEGORIES } from '../constants.js'

const EMPTY = { type: '', title: '', category: '', detail: '', place: '', pickup_point: '', secret_detail: '' }

export default function PostForm() {
  const { id } = useParams() // only set when editing
  const [params] = useSearchParams()
  const navigate = useNavigate()
  const editing = Boolean(id)

  const [form, setForm] = useState({ ...EMPTY, type: params.get('type') || '' })
  const [photo, setPhoto] = useState(null)
  const [currentPhoto, setCurrentPhoto] = useState(null)
  const [loading, setLoading] = useState(editing)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  // When editing, fill the form with the post's current values.
  useEffect(() => {
    if (!editing) return
    api(`/posts/${id}`)
      .then((post) => {
        if (!post.is_owner) return navigate(`/posts/${id}`, { replace: true })
        setForm(Object.fromEntries(Object.keys(EMPTY).map((key) => [key, post[key] ?? ''])))
        setCurrentPhoto(photoUrl(post.photo_url))
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false))
  }, [editing, id, navigate])

  const update = (field) => (event) => setForm({ ...form, [field]: event.target.value })
  const isFound = form.type === 'FOUND'

  const submit = async (event) => {
    event.preventDefault()
    if (!form.type) return setError('Please choose: did you lose or find this item?')
    setBusy(true)
    setError('')
    try {
      const body = { ...form, secret_detail: isFound ? form.secret_detail : '' }
      let post
      if (editing) {
        delete body.type // the type can't change after posting
        post = await api(`/posts/${id}`, { method: 'PATCH', json: body })
      } else {
        post = await api('/posts', { method: 'POST', json: body })
      }
      // The photo is uploaded separately, after the post exists.
      if (photo) {
        const data = new FormData()
        data.append('photo', photo)
        await api(`/posts/${post.id}/photo`, { method: 'POST', form: data })
      }
      navigate(`/posts/${post.id}`)
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  if (loading) return <Spinner />

  return (
    <div className="narrow">
      <h1>{editing ? 'Edit post' : 'New post'}</h1>

      <form onSubmit={submit} className="form card">
        {!editing && (
          <fieldset className="type-choice">
            <legend>What happened?</legend>
            <button type="button" className={`type-option lost ${form.type === 'LOST' ? 'selected' : ''}`} onClick={() => setForm({ ...form, type: 'LOST' })}>
              <Megaphone size={26} />
              <strong>I lost something</strong>
              <span>Ask others to keep an eye out</span>
            </button>
            <button type="button" className={`type-option found ${isFound ? 'selected' : ''}`} onClick={() => setForm({ ...form, type: 'FOUND' })}>
              <HandHeart size={26} />
              <strong>I found something</strong>
              <span>Help it find its owner</span>
            </button>
          </fieldset>
        )}

        <label>
          What is it?
          <input value={form.title} onChange={update('title')} required minLength={3} maxLength={100} placeholder="e.g. Black leather wallet" />
        </label>

        <div className="form-row">
          <label>
            Category
            <select value={form.category} onChange={update('category')} required>
              <option value="" disabled>Choose…</option>
              {CATEGORIES.map((c) => (
                <option key={c.value} value={c.value}>{c.label}</option>
              ))}
            </select>
          </label>
          <label>
            {isFound ? 'Where did you find it?' : 'Where did you last see it?'}
            <input value={form.place} onChange={update('place')} required minLength={2} maxLength={100} placeholder="e.g. ENG4 room 301" />
          </label>
        </div>

        <label>
          Description
          <textarea value={form.detail} onChange={update('detail')} required maxLength={2000} rows={4}
            placeholder={isFound ? 'What does it look like? When did you find it?' : 'Colour, brand, stickers, anything that helps people recognise it.'} />
        </label>

        {isFound && (
          <>
            <label>
              <span>Where can the owner pick it up? <span className="optional">optional</span></span>
              <input value={form.pickup_point} onChange={update('pickup_point')} maxLength={100} placeholder="e.g. CEDT office, ENG4 3rd floor" />
            </label>

            <div className="secret-field">
              <label>
                <span className="label-with-icon"><Lock size={16} /> Secret detail <span className="optional">optional, only you can see it</span></span>
                <input value={form.secret_detail} onChange={update('secret_detail')} maxLength={500} placeholder="e.g. There is a cat sticker inside" />
              </label>
              <p className="hint">
                Something only the real owner would know. Leave it out of the description and photo,
                then ask people who claim the item to describe it.
              </p>
            </div>
          </>
        )}

        <div>
          <span className="field-label"><span>Photo <span className="optional">optional</span></span></span>
          <PhotoPicker file={photo} onChange={setPhoto} currentUrl={currentPhoto}
            label={isFound ? 'Add a photo of the item' : 'Add a photo, if you have one'} />
        </div>

        <ErrorBox>{error}</ErrorBox>
        <button className="btn btn-primary btn-block" disabled={busy}>
          {busy ? 'Saving…' : editing ? 'Save changes' : 'Post it'}
        </button>
      </form>
    </div>
  )
}
