import { Outlet, Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

export default function Layout() {
  const { user, logout, isAdmin } = useAuth()
  const navigate = useNavigate()

  const handleLogout = () => {
    logout()
    navigate('/')
  }

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      <header className="border-b border-slate-800 px-6 py-3 flex items-center justify-between">
        <Link to={user ? (isAdmin ? '/admin' : '/dashboard') : '/'} className="flex items-center gap-2">
          <span className="text-xl">💜</span>
          <span className="font-bold text-white tracking-tight text-sm">Girl Geeks 2026</span>
        </Link>

        <nav className="flex items-center gap-4 text-sm">
          {user && !isAdmin && (
            <>
              <Link to="/dashboard" className="text-slate-400 hover:text-white transition-colors">Dashboard</Link>
              <Link to="/team/register" className="text-slate-400 hover:text-white transition-colors">Team</Link>
              <Link to="/submit" className="text-slate-400 hover:text-white transition-colors">Submit</Link>
            </>
          )}
          {isAdmin && (
            <>
              <Link to="/admin" className="text-slate-400 hover:text-white transition-colors">Overview</Link>
              <Link to="/admin/teams" className="text-slate-400 hover:text-white transition-colors">Teams</Link>
              <Link to="/admin/submissions" className="text-slate-400 hover:text-white transition-colors">Submissions</Link>
              <Link to="/admin/timeline" className="text-slate-400 hover:text-white transition-colors">Timeline</Link>
            </>
          )}
          {user && (
            <div className="flex items-center gap-2 ml-2 pl-4 border-l border-slate-800">
              {user.avatar_url && <img src={user.avatar_url} className="w-6 h-6 rounded-full" />}
              <span className="text-slate-400 text-xs">{user.name?.split(' ')[0]}</span>
              <button onClick={handleLogout} className="text-xs text-slate-600 hover:text-red-400 transition-colors">Sign out</button>
            </div>
          )}
        </nav>
      </header>

      <main className="flex-1 px-6 py-8 max-w-6xl mx-auto w-full">
        <Outlet />
      </main>

      <footer className="border-t border-slate-800 px-6 py-3 text-center text-slate-700 text-xs">
        Girl Geeks 2026 · AI-powered Event Lifecycle Platform
      </footer>
    </div>
  )
}
