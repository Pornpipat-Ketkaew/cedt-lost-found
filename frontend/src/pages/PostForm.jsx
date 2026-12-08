// "Report an item" (/new) is a short step-by-step form: one question group per
// screen, then a page to check everything before posting (the pattern used by
// GOV.UK and most government and bank forms, because people make fewer mistakes).
// "Edit post" (/posts/:id/edit) shows the same fields on one page.
import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { api, photoUrl } from '../api.js'
import { ErrorBox, Spinner } from '../components/Feedback.jsx'
import PhotoPicker from '../components/PhotoPicker.jsx'
import { CATEGORIES, categoryOf } from '../constants.js'

const EMPTY = { type: '', title: '', category: '', detail: '', place: '', pickup_point: '', secret_detail: '' }

// Which steps a report has. Found items get one extra step for the secret detail.
function stepsFor(type) {
  return [
    { id: 'type', name: 'Lost or found' },
    { id: 'item', name: 'The item' },
    { id: 'place', name: 'Where' },
    ...(type === 'FOUND' ? [{ id: 'secret', name: 'Secret detail' }] : []),
    { id: 'check', name: 'Check and post' },
  ]
}

export default function PostForm() {
  const { id } = useParams() // only set when editing
  const [params] = useSearchParams()
  const navigate = useNavigate()
  const editing = Boolean(id)
  const presetType = params.get('type') === 'LOST' || params.get('type') === 'FOUND' ? params.get('type') : ''

  const [form, setForm] = useState({ ...EMPTY, type: presetType })
  const [photo, setPhoto] = useState(null)
  const [currentPhoto, setCurrentPhoto] = useState(null)
  // Coming from "I lost something" / "I found something" already answers step 1.
  const [step, setStep] = useState(presetType ? 1 : 0)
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

  // After moving to another step, put focus on its heading so screen readers
  // announce the new question (but not on the first page load).
  const firstRender = useRef(true)
  useEffect(() => {
    if (firstRender.current) {
      firstRender.current = false
      return
    }
    document.getElementById('step-title')?.focus()
    window.scrollTo(0, 0)
  }, [step])

  const update = (field) => (event) => setForm({ ...form, [field]: event.target.value })
  const isFound = form.type === 'FOUND'
  const steps = stepsFor(form.type)
  const current = steps[step]

  const save = async () => {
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

  // Each step is its own <form>, so the browser checks "required" fields
  // before we move on.
  const next = (event) => {
    event.preventDefault()
    setError('')
    if (current.id === 'check') return save()
    setStep(step + 1)
  }
  const back = () => setStep(Math.max(0, step - 1))
  const goTo = (stepId) => setStep(steps.findIndex((s) => s.id === stepId))

  if (loading) return <Spinner />

  // ---------- Fields, shared by the steps and the edit page ----------
  const typeField = (
    <fieldset className="choice-list">
      <legend className="sr-only">Did you lose or find the item?</legend>
      <label className="choice">
        <input type="radio" name="type" value="LOST" checked={form.type === 'LOST'} onChange={update('type')} required />
        <strong>I lost something</strong>
        <span>People who find it can contact you.</span>
      </label>
      <label className="choice">
        <input type="radio" name="type" value="FOUND" checked={isFound} onChange={update('type')} required />
        <strong>I found something</strong>
        <span>The owner can claim it by describing it.</span>
      </label>
    </fieldset>
  )

  const itemFields = (
    <>
      <label>
        What is it?
        <input value={form.title} onChange={update('title')} required minLength={3} maxLength={100} placeholder="e.g. Black leather wallet" />
      </label>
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
        Description
        <textarea value={form.detail} onChange={update('detail')} required maxLength={2000} rows={4}
          placeholder={isFound ? 'What does it look like? When did you find it?' : 'Colour, brand, stickers, anything that helps people recognise it.'} />
        <span className="hint">{isFound ? 'Leave out anything only the owner would know. You can add that as a secret detail.' : 'The more detail, the easier it is to spot.'}</span>
      </label>
      <div>
        <span className="field-label"><span>Photo <span className="optional">optional</span></span></span>
        <PhotoPicker file={photo} onChange={setPhoto} currentUrl={currentPhoto}
          label={isFound ? 'Add a photo of the item' : 'Add a photo, if you have one'} />
      </div>
    </>
  )

  const placeFields = (
    <>
      <label>
        {isFound ? 'Where did you find it?' : 'Where did you last see it?'}
        <input value={form.place} onChange={update('place')} required minLength={2} maxLength={100} placeholder="e.g. ENG4 room 301" />
      </label>
      {isFound && (
        <label>
          <span>Where can the owner pick it up? <span className="optional">optional</span></span>
          <input value={form.pickup_point} onChange={update('pickup_point')} maxLength={100} placeholder="e.g. CEDT office, ENG4 3rd floor" />
          <span className="hint">If you leave it with staff, say where. Otherwise people will contact you.</span>
        </label>
      )}
    </>
  )

  const secretField = (
    <div className="secret-field">
      <label>
        <span>Secret detail <span className="optional">optional · only you will see it</span></span>
        <input value={form.secret_detail} onChange={update('secret_detail')} maxLength={500} placeholder="e.g. There is a cat sticker inside" />
      </label>
      <p className="hint">
        Something only the real owner would know. When someone claims the item, check that they describe it correctly.
      </p>
    </div>
  )

  // ---------- Edit page: everything on one page ----------
  if (editing) {
    return (
      <div className="narrow">
        <Link to={`/posts/${id}`} className="back-link">Back to the post</Link>
        <h1>Edit post</h1>
        <form onSubmit={(e) => { e.preventDefault(); save() }} className="form" style={{ marginTop: 20 }}>
          {itemFields}
          {placeFields}
          {isFound && secretField}
          <ErrorBox>{error}</ErrorBox>
          <div className="step-nav">
            <Link to={`/posts/${id}`} className="btn btn-ghost">Cancel</Link>
            <button className="btn btn-primary" disabled={busy}>{busy ? 'Saving…' : 'Save changes'}</button>
          </div>
        </form>
      </div>
    )
  }

  // ---------- New report: one step at a time ----------
  const titles = {
    type: ['Did you lose or find something?', 'Choose one to start.'],
    item: [isFound ? 'What did you find?' : 'What did you lose?', 'A short name and a description help people recognise it.'],
    place: [isFound ? 'Where did you find it?' : 'Where did you last see it?', 'A building and room number is perfect.'],
    secret: ['Add a secret detail', 'This helps you check that the person claiming the item really owns it.'],
    check: ['Check your report', 'Make sure everything is right before you post it.'],
  }
  const [title, intro] = titles[current.id]

  return (
    <div className="narrow">
      <ol className="steps" aria-label="Progress">
        {steps.map((s, i) => (
          <li key={s.id} className={i < step ? 'done' : i === step ? 'current' : ''} aria-current={i === step ? 'step' : undefined}>
            <span>{s.name}</span>
          </li>
        ))}
      </ol>

      <p className="step-caption">Step {step + 1} of {steps.length}</p>
      <h1 className="step-title" id="step-title" tabIndex={-1}>{title}</h1>
      <p className="step-intro">{intro}</p>

      <form onSubmit={next} className="form" key={current.id}>
        {current.id === 'type' && typeField}
        {current.id === 'item' && itemFields}
        {current.id === 'place' && placeFields}
        {current.id === 'secret' && secretField}
        {current.id === 'check' && (
          <dl className="review">
            <dt>Type</dt><dd>{isFound ? 'Found' : 'Lost'}</dd>
            <dd className="change"><button type="button" className="btn-link" onClick={() => goTo('type')}>Change</button></dd>
            <dt>Item</dt><dd>{form.title}</dd>
            <dd className="change"><button type="button" className="btn-link" onClick={() => goTo('item')}>Change</button></dd>
            <dt>Category</dt><dd>{categoryOf(form.category).label}</dd><dd className="change" />
            <dt>Description</dt><dd>{form.detail}</dd><dd className="change" />
            <dt>Photo</dt><dd>{photo ? photo.name : 'No photo'}</dd><dd className="change" />
            <dt>{isFound ? 'Found at' : 'Last seen at'}</dt><dd>{form.place}</dd>
            <dd className="change"><button type="button" className="btn-link" onClick={() => goTo('place')}>Change</button></dd>
            {isFound && (
              <>
                <dt>Pick up at</dt><dd>{form.pickup_point || 'Contact me'}</dd><dd className="change" />
                <dt>Secret detail</dt><dd>{form.secret_detail || 'None'}</dd>
                <dd className="change"><button type="button" className="btn-link" onClick={() => goTo('secret')}>Change</button></dd>
              </>
            )}
          </dl>
        )}

        <ErrorBox>{error}</ErrorBox>
        <div className="step-nav">
          {step > 0 ? (
            <button type="button" className="btn btn-ghost" onClick={back}>Back</button>
          ) : (
            <Link to="/" className="btn btn-ghost">Cancel</Link>
          )}
          <button className="btn btn-primary" disabled={busy}>
            {current.id === 'check' ? (busy ? 'Posting…' : 'Post it') : 'Continue'}
          </button>
        </div>
      </form>
    </div>
  )
}
