import { useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth.jsx'
import { ErrorBox } from '../components/Feedback.jsx'

// After logging in, go back to the page that asked for it (or home).
const backTo = (location) => location.state?.from || '/'

function useGoBack() {
  const navigate = useNavigate()
  const location = useLocation()
  return () => navigate(backTo(location), { replace: true })
}

export function Login() {
  const { user, login } = useAuth()
  const goBack = useGoBack()
  const location = useLocation()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  if (user) return <Navigate to={backTo(location)} replace />

  const submit = async (event) => {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      await login(email, password)
      goBack()
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  return (
    <div className="auth-page card">
      <h1>Welcome back</h1>
      <p className="muted">Log in to post items and send claims.</p>
      <form onSubmit={submit} className="form">
        <label>
          Email
          <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="email" />
        </label>
        <label>
          Password
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required autoComplete="current-password" />
        </label>
        <ErrorBox>{error}</ErrorBox>
        <button className="btn btn-primary btn-block" disabled={busy}>
          {busy ? 'Logging in…' : 'Log in'}
        </button>
      </form>
      <p className="muted center">
        New here? <Link to="/register" state={location.state}>Create an account</Link>
      </p>
    </div>
  )
}

export function Register() {
  const { user, register } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [form, setForm] = useState({ name: '', email: '', student_id: '', discord: '', password: '' })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  if (user && !busy) return <Navigate to={backTo(location)} replace />

  const update = (field) => (event) => setForm({ ...form, [field]: event.target.value })

  const submit = async (event) => {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      const created = await register(form)
      // New accounts confirm their email first (if the server asks for it).
      if (created.needs_verification) navigate('/verify', { replace: true, state: location.state })
      else navigate(backTo(location), { replace: true })
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  return (
    <div className="auth-page card">
      <h1>Create an account</h1>
      <p className="muted">So people can contact you when your item turns up.</p>
      <form onSubmit={submit} className="form">
        <label>
          Name
          <input value={form.name} onChange={update('name')} required maxLength={80} autoComplete="name" />
        </label>
        <label>
          University email
          <input type="email" value={form.email} onChange={update('email')} required autoComplete="email" placeholder="6833xxxxxx@student.chula.ac.th" />
        </label>
        <div className="form-row">
          <label>
            <span>Student ID <span className="optional">optional</span></span>
            <input value={form.student_id} onChange={update('student_id')} inputMode="numeric" pattern="\d{10}" title="10 digits" placeholder="10 digits" />
          </label>
          <label>
            <span>Discord <span className="optional">optional</span></span>
            <input value={form.discord} onChange={update('discord')} maxLength={40} placeholder="username" />
          </label>
        </div>
        <label>
          Password
          <input type="password" value={form.password} onChange={update('password')} required minLength={8} maxLength={72} autoComplete="new-password" />
          <small className="hint">At least 8 characters.</small>
        </label>
        <ErrorBox>{error}</ErrorBox>
        <small className="hint">
          By creating an account you agree to the <Link to="/privacy" target="_blank">privacy notice</Link>.
        </small>
        <button className="btn btn-primary btn-block" disabled={busy}>
          {busy ? 'Creating account…' : 'Create account'}
        </button>
      </form>
      <p className="muted center">
        Already have an account? <Link to="/login" state={location.state}>Log in</Link>
      </p>
    </div>
  )
}

export function Verify() {
  const { user, verify, sendCode } = useAuth()
  const goBack = useGoBack()
  const [code, setCode] = useState('')
  const [error, setError] = useState('')
  const [info, setInfo] = useState('')
  const [busy, setBusy] = useState(false)

  if (!user.needs_verification && !busy) return <Navigate to="/" replace />

  const submit = async (event) => {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      await verify(code)
      goBack()
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  const resend = async () => {
    setError('')
    setInfo('')
    try {
      await sendCode()
      setInfo(`A new code was sent to ${user.email}.`)
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <div className="auth-page card">
      <h1>Check your email</h1>
      <p className="muted">
        We sent a 6-digit code to <strong>{user.email}</strong>. Enter it below to finish setting up your
        account. You need a verified email to post items and send claims.
      </p>
      <form onSubmit={submit} className="form">
        <label>
          Code
          <input
            value={code}
            onChange={(e) => setCode(e.target.value.replace(/\D/g, '').slice(0, 6))}
            required
            inputMode="numeric"
            autoComplete="one-time-code"
            pattern="\d{6}"
            title="6 digits"
            placeholder="123456"
            className="code-input"
          />
        </label>
        <ErrorBox>{error}</ErrorBox>
        {info && <p className="hint" role="status">{info}</p>}
        <button className="btn btn-primary btn-block" disabled={busy || code.length !== 6}>
          {busy ? 'Checking…' : 'Verify email'}
        </button>
      </form>
      <p className="muted center">No email after a minute? Check your spam folder.</p>
      <p className="center">
        <button type="button" className="btn-link" onClick={resend}>Send a new code</button>
      </p>
    </div>
  )
}
