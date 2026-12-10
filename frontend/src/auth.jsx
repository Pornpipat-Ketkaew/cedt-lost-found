// Keeps track of who is logged in, for the whole app.
import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { api, tokenStore } from './api.js'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  // false while we check a saved token (if there is no token, we are ready at once)
  const [ready, setReady] = useState(() => !tokenStore.get())

  // On page load: if a token was saved earlier, ask the backend who it belongs to.
  useEffect(() => {
    if (!tokenStore.get()) return
    api('/auth/me')
      .then(setUser)
      .catch(() => tokenStore.clear()) // expired or invalid
      .finally(() => setReady(true))
  }, [])

  const finishLogin = ({ access_token, user }) => {
    tokenStore.set(access_token)
    setUser(user)
    return user
  }

  const login = useCallback(async (email, password) => {
    // /auth/login uses the standard OAuth2 form, where the email goes in "username".
    const form = new URLSearchParams({ username: email, password })
    return finishLogin(await api('/auth/login', { method: 'POST', form }))
  }, [])

  const register = useCallback(async (data) => finishLogin(await api('/auth/register', { method: 'POST', json: data })), [])

  // Email verification: enter the 6-digit code, or ask for a new one.
  const verify = useCallback(async (code) => finishLogin(await api('/auth/verify', { method: 'POST', json: { code } })), [])
  const sendCode = useCallback(() => api('/auth/verify/send', { method: 'POST' }), [])

  const logout = useCallback(() => {
    tokenStore.clear()
    setUser(null)
  }, [])

  return (
    <AuthContext.Provider value={{ user, setUser, ready, login, register, verify, sendCode, logout }}>
      {children}
    </AuthContext.Provider>
  )
}

export const useAuth = () => useContext(AuthContext)
