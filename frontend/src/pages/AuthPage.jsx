import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'

export default function AuthPage() {
  const navigate = useNavigate()
  const [mode, setMode] = useState('register') // 'register' | 'login'
  const [form, setForm] = useState({ username: '', email: '', password: '', confirm: '' })
  const [error, setError] = useState('')
  const [suggestions, setSuggestions] = useState([])
  const [showSuggest, setShowSuggest] = useState(false)

  // Mock registered users stored in localStorage
  function getUsers() {
    return JSON.parse(localStorage.getItem('rb_users') || '[]')
  }

  function handleUsernameChange(e) {
    const val = e.target.value
    setForm(f => ({ ...f, username: val }))
    if (mode === 'login' && val.length > 0) {
      const users = getUsers()
      const matches = users.filter(u => u.username.toLowerCase().startsWith(val.toLowerCase()))
      setSuggestions(matches.slice(0, 5))
      setShowSuggest(matches.length > 0)
    } else {
      setShowSuggest(false)
    }
  }

  function handleSubmit(e) {
    e.preventDefault()
    setError('')

    if (mode === 'register') {
      if (!form.username || !form.email || !form.password) {
        setError('All fields are required.')
        return
      }
      if (form.password !== form.confirm) {
        setError('Passwords do not match.')
        return
      }
      const users = getUsers()
      if (users.find(u => u.username === form.username)) {
        setError('Username already exists.')
        return
      }
      const newUser = { username: form.username, email: form.email, password: form.password }
      localStorage.setItem('rb_users', JSON.stringify([...users, newUser]))
      localStorage.setItem('rb_user', JSON.stringify(newUser))
      navigate('/dashboard')
    } else {
      const users = getUsers()
      const user = users.find(u => u.username === form.username && u.password === form.password)
      if (!user) {
        setError('Invalid username or password.')
        return
      }
      localStorage.setItem('rb_user', JSON.stringify(user))
      navigate('/dashboard')
    }
  }

  return (
    <div className="bg-app min-h-screen flex flex-col">
      {/* Top logo bar */}
      <div className="mx-auto flex w-full max-w-4xl items-center gap-2 px-6 py-4 md:px-0">
        <div className="w-8 h-8 rounded-md flex items-center justify-center text-white text-xs font-bold"
             style={{ background: '#c4613a' }}>
          RB
        </div>
        <span className="text-sm font-semibold text-gray-800 tracking-tight">RuralBiz Advisor</span>
      </div>

      {/* Main content */}
      <div className="auth-layout">
        {/* Left: Hero copy */}
        <div className="auth-hero hidden md:block animate-fade-in-left">
          <p className="text-xs font-semibold tracking-widest uppercase mb-6"
             style={{ color: '#c4613a' }}>
            SIH 2026 / 26091
          </p>
          <h1 className="font-serif text-5xl leading-tight text-gray-900 mb-6 max-w-md">
            Build your next business decision with confidence.
          </h1>
          <p className="text-gray-500 text-sm leading-relaxed max-w-xs">
            A practical home for rural entrepreneurs to ask, plan, and grow.
          </p>
        </div>

        {/* Right: Auth card */}
        <div className="auth-panel w-full animate-fade-in animate-delay-200">
          <div className="auth-card rounded-2xl">
            <h2 className="text-xl font-semibold text-gray-900 mb-1">
              {mode === 'register' ? 'Create your account' : 'Welcome back'}
            </h2>
            <p className="text-sm text-gray-500 mb-6">
              {mode === 'register'
                ? 'Start a private workspace for your business questions.'
                : 'Log in to continue to your workspace.'}
            </p>

            <form onSubmit={handleSubmit} className="space-y-4">
              {/* Username */}
              <div className="relative">
                <label className="block text-xs font-medium text-gray-700 mb-1">Username</label>
                <input
                  id="username-input"
                  type="text"
                  autoComplete="off"
                  value={form.username}
                  onChange={handleUsernameChange}
                  onFocus={() => mode === 'login' && form.username && setShowSuggest(suggestions.length > 0)}
                  onBlur={() => setTimeout(() => setShowSuggest(false), 150)}
                  className="w-full border border-gray-200 rounded-lg px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:border-transparent transition-all"
                  style={{ '--tw-ring-color': '#1a3d2b' }}
                  placeholder=""
                />
                {/* Autocomplete dropdown */}
                {showSuggest && (
                  <div className="absolute z-10 w-full mt-1 bg-gray-900 rounded-lg shadow-lg overflow-hidden">
                    {suggestions.map(u => (
                      <button
                        key={u.username}
                        type="button"
                        onMouseDown={() => {
                          setForm(f => ({ ...f, username: u.username }))
                          setShowSuggest(false)
                        }}
                        className="w-full text-left px-4 py-2.5 text-sm text-white hover:bg-gray-700 transition-colors">
                        {u.username}
                      </button>
                    ))}
                  </div>
                )}
              </div>

              {/* Email — only on register */}
              {mode === 'register' && (
                <div>
                  <label className="block text-xs font-medium text-gray-700 mb-1">Email</label>
                  <input
                    id="email-input"
                    type="email"
                    value={form.email}
                    onChange={e => setForm(f => ({ ...f, email: e.target.value }))}
                    className="w-full border border-gray-200 rounded-lg px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:border-transparent transition-all"
                    style={{ '--tw-ring-color': '#1a3d2b' }}
                  />
                </div>
              )}

              {/* Password */}
              <div>
                <label className="block text-xs font-medium text-gray-700 mb-1">Password</label>
                <input
                  id="password-input"
                  type="password"
                  value={form.password}
                  onChange={e => setForm(f => ({ ...f, password: e.target.value }))}
                  className="w-full border border-gray-200 rounded-lg px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:border-transparent transition-all"
                  style={{ '--tw-ring-color': '#1a3d2b' }}
                />
              </div>

              {/* Password confirmation — only on register */}
              {mode === 'register' && (
                <div>
                  <label className="block text-xs font-medium text-gray-700 mb-1">Password confirmation</label>
                  <input
                    id="confirm-input"
                    type="password"
                    value={form.confirm}
                    onChange={e => setForm(f => ({ ...f, confirm: e.target.value }))}
                    className="w-full border border-gray-200 rounded-lg px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:border-transparent transition-all"
                    style={{ '--tw-ring-color': '#1a3d2b' }}
                  />
                </div>
              )}

              {error && (
                <p className="text-xs font-medium" style={{ color: '#c4613a' }}>{error}</p>
              )}

              <button
                id="submit-btn"
                type="submit"
                className="w-full py-3 rounded-lg text-sm font-semibold text-white transition-all duration-200 hover:opacity-90 active:scale-[0.98] mt-2"
                style={{ background: '#1a3d2b' }}>
                {mode === 'register' ? 'Create account' : 'Log in'}
              </button>
            </form>

            <p className="text-center text-xs text-gray-500 mt-5">
              {mode === 'register' ? (
                <>Already registered?{' '}
                  <button onClick={() => { setMode('login'); setError('') }}
                          className="font-medium underline cursor-pointer bg-transparent border-none text-xs"
                          style={{ color: '#1a3d2b' }}>
                    Log in
                  </button>
                </>
              ) : (
                <>Don't have an account?{' '}
                  <button onClick={() => { setMode('register'); setError('') }}
                          className="font-medium underline cursor-pointer bg-transparent border-none text-xs"
                          style={{ color: '#1a3d2b' }}>
                    Create one
                  </button>
                </>
              )}
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}
