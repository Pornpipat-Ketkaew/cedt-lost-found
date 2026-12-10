import { Link, Route, Routes } from 'react-router-dom'
import Navbar from './components/Navbar.jsx'
import RequireAuth from './components/RequireAuth.jsx'
import Dashboard from './pages/Dashboard.jsx'
import Home from './pages/Home.jsx'
import { Login, Register, Verify } from './pages/AuthPages.jsx'
import VerifyBanner from './components/VerifyBanner.jsx'
import NotFound from './pages/NotFound.jsx'
import PostForm from './pages/PostForm.jsx'
import PostPage from './pages/PostPage.jsx'
import Privacy from './pages/Privacy.jsx'

export default function App() {
  return (
    <>
      <Navbar />
      <main className="container main">
        <VerifyBanner />
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/posts/:id" element={<PostPage />} />
          <Route path="/new" element={<RequireAuth><PostForm /></RequireAuth>} />
          <Route path="/posts/:id/edit" element={<RequireAuth><PostForm /></RequireAuth>} />
          <Route path="/me" element={<RequireAuth><Dashboard /></RequireAuth>} />
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="/verify" element={<RequireAuth><Verify /></RequireAuth>} />
          <Route path="/privacy" element={<Privacy />} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </main>
      <footer className="footer">
        <div className="container">
          <span>CEDT Lost &amp; Found · Faculty of Engineering, Chulalongkorn University</span>
          <nav>
            <Link to="/privacy">Privacy</Link>
            <a href="https://github.com/Pornpipat-Ketkaew/cedt-lost-found">Source code</a>
          </nav>
        </div>
      </footer>
    </>
  )
}
