import { LogOut, Plus } from 'lucide-react'
import { Link, NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth.jsx'

export default function Navbar() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  return (
    <header className="navbar">
      <div className="container navbar-inner">
        <Link to="/" className="brand">
          <span className="brand-cedt">CEDT </span>Lost &amp; Found
        </Link>

        <nav className="nav-links">
          {user ? (
            <>
              <NavLink to="/me" className="nav-link">My items</NavLink>
              <Link to="/new" className="btn btn-primary btn-sm">
                <Plus size={16} /> Report an item
              </Link>
              <button
                className="icon-btn"
                title={`Log out ${user.name}`}
                aria-label={`Log out ${user.name}`}
                onClick={() => {
                  logout()
                  navigate('/')
                }}
              >
                <LogOut size={17} />
              </button>
            </>
          ) : (
            <>
              <NavLink to="/login" className="nav-link">Log in</NavLink>
              <Link to="/register" className="btn btn-ghost btn-sm">Sign up</Link>
            </>
          )}
        </nav>
      </div>
    </header>
  )
}
