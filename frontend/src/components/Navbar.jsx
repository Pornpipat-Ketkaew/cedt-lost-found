import { LayoutDashboard, LogOut, Plus, Search } from 'lucide-react'
import { Link, NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth.jsx'

export default function Navbar() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  return (
    <header className="navbar">
      <div className="container navbar-inner">
        <Link to="/" className="brand">
          <span className="brand-logo">
            <Search size={18} strokeWidth={3} />
          </span>
          <span>
            <span className="brand-cedt">CEDT </span><strong>Lost &amp; Found</strong>
          </span>
        </Link>

        <nav className="nav-links">
          {user ? (
            <>
              <NavLink to="/me" className="nav-link">
                <LayoutDashboard size={18} /> <span className="hide-sm">My items</span>
              </NavLink>
              <Link to="/new" className="btn btn-primary btn-sm">
                <Plus size={18} /> <span className="hide-sm">New post</span>
              </Link>
              <button
                className="icon-btn"
                title={`Log out ${user.name}`}
                onClick={() => {
                  logout()
                  navigate('/')
                }}
              >
                <LogOut size={18} />
              </button>
            </>
          ) : (
            <>
              <NavLink to="/login" className="nav-link">Log in</NavLink>
              <Link to="/register" className="btn btn-primary btn-sm">Sign up</Link>
            </>
          )}
        </nav>
      </div>
    </header>
  )
}
