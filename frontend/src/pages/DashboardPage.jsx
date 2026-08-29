import { useNavigate } from 'react-router-dom'
import Navbar from '../components/Navbar'

export default function DashboardPage() {
  const navigate = useNavigate()
  const user = JSON.parse(localStorage.getItem('rb_user') || '{}')
  const username = user.username || 'Entrepreneur'

  return (
    <div className="bg-app min-h-screen flex flex-col">
      <Navbar showNavigation />

      <main className="dashboard-layout animate-fade-in">
      {/* Hero */}
      <div className="dashboard-hero">
        <p className="text-xs font-semibold tracking-widest uppercase mb-3"
           style={{ color: '#c4613a' }}>
          Your Workspace
        </p>

        <div className="flex items-start justify-between">
          <div>
            <h1 className="font-serif text-5xl text-gray-900 mb-3">
              Good to see you, {username}.
            </h1>
            <p className="text-gray-500 text-sm">
              Turn local knowledge into your next practical move.
            </p>
          </div>

          {/* Workspace active badge */}
          <div className="flex items-center gap-2 border border-gray-200 bg-white rounded-full px-4 py-1.5 text-xs font-medium text-gray-600 shadow-sm mt-2 animate-fade-in animate-delay-300">
            <span className="w-2 h-2 rounded-full animate-pulse-dot" style={{ background: '#1a3d2b' }} />
            Workspace active
          </div>
        </div>
      </div>

      {/* Cards */}
      <div className="dashboard-cards animate-fade-in animate-delay-200">
        {/* Card 1 — AI Advisor */}
        <div className="rounded-2xl p-8 relative overflow-hidden"
             style={{ background: '#e8f4ee' }}>
          {/* Decorative circle */}
          <div className="absolute -top-8 -right-8 w-36 h-36 rounded-full opacity-20"
               style={{ background: '#1a3d2b' }} />

          <p className="text-xs font-semibold tracking-widest uppercase mb-4"
             style={{ color: '#2d5c42' }}>
            AI Business Advisor
          </p>
          <h2 className="font-serif text-3xl leading-snug text-gray-900 mb-4 max-w-xs">
            Make your next move clearer.
          </h2>
          <p className="text-sm text-gray-600 mb-7 max-w-xs leading-relaxed">
            Ask about your idea, customers, local opportunities, or the costs you need to plan for.
          </p>
          <button
            id="open-advisor-btn"
            onClick={() => navigate('/advisor')}
            className="flex items-center gap-2 px-5 py-2.5 rounded-lg text-sm font-semibold text-white transition-all duration-200 hover:opacity-90 active:scale-[0.98]"
            style={{ background: '#1a3d2b' }}>
            Open advisor
            <span className="text-base">→</span>
          </button>
        </div>

        {/* Card 2 — Start with a question */}
        <div className="bg-white rounded-2xl p-8 border border-gray-100 shadow-sm animate-fade-in animate-delay-300">
          <p className="text-xs font-semibold tracking-widest uppercase mb-8"
             style={{ color: '#c4613a' }}>
            01
          </p>
          <h2 className="font-serif text-3xl leading-snug text-gray-900 mb-3">
            Start with a question
          </h2>
          <p className="text-sm text-gray-500 leading-relaxed max-w-xs">
            Your conversation history stays linked to your account, ready for the next session.
          </p>
        </div>
      </div>
      </main>
    </div>
  )
}
