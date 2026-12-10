import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import { AuthProvider } from '../auth.jsx'
import { tokenStore } from '../api.js'
import RequireAuth from '../components/RequireAuth.jsx'
import VerifyBanner from '../components/VerifyBanner.jsx'
import { Verify } from './AuthPages.jsx'

const me = { id: 1, name: 'Moo', email: 'moo@student.chula.ac.th', role: 'student', email_verified: false, needs_verification: true }

function renderWithUser(ui, { path = '/verify' } = {}) {
  tokenStore.set('token')
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (url, options = {}) => {
    const path = new URL(url).pathname
    if (path === '/auth/me') return new Response(JSON.stringify(me))
    if (path === '/auth/verify') {
      const { code } = JSON.parse(options.body)
      return code === '123456'
        ? new Response(JSON.stringify({ access_token: 't2', user: { ...me, email_verified: true, needs_verification: false } }))
        : new Response(JSON.stringify({ detail: 'That code is not right. Check the email and try again.' }), { status: 400 })
    }
    return new Response(null, { status: 204 })
  })
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>{ui}</AuthProvider>
    </MemoryRouter>,
  )
}

describe('Verify page', () => {
  it('keeps only digits, at most 6', async () => {
    renderWithUser(<RequireAuth><Verify /></RequireAuth>)
    const box = await screen.findByLabelText('Code')
    await userEvent.type(box, '12a34-5678')
    expect(box).toHaveValue('123456')
    expect(screen.getByRole('button', { name: 'Verify email' })).toBeEnabled()
  })

  it('shows the server message for a wrong code', async () => {
    renderWithUser(<RequireAuth><Verify /></RequireAuth>)
    await userEvent.type(await screen.findByLabelText('Code'), '000000')
    await userEvent.click(screen.getByRole('button', { name: 'Verify email' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('That code is not right')
  })
})

describe('VerifyBanner', () => {
  it('reminds an unverified user on other pages', async () => {
    renderWithUser(<VerifyBanner />, { path: '/' })
    expect(await screen.findByText(/verify your email/i)).toBeInTheDocument()
  })
})
