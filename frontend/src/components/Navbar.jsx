import { Link, useNavigate } from 'react-router-dom'

export default function Navbar({ showNavigation = false }) {
  const navigate = useNavigate()

  function handleLogout() {
    localStorage.removeItem('rb_user')
    navigate('/')
  }

  return (
    <nav className="app-nav">
      {/* Logo */}
      <Link to="/dashboard" className="flex items-center gap-2 no-underline">
        <div className="w-8 h-8 rounded-md flex items-center justify-center text-white text-xs font-bold"
             style={{ background: '#c4613a' }}>
          RB
        </div>
        <span className="text-sm font-semibold text-gray-800 tracking-tight">RuralBiz Advisor</span>
      </Link>

      {showNavigation && (
        <div className="app-nav-links">
          <Link to="/dashboard">Dashboard</Link>
          <Link to="/advisor">AI Advisor</Link>
          <button type="button" onClick={handleLogout}>Log out</button>
        </div>
      )}
    </nav>
  )
}
