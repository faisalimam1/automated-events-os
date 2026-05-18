import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useGoogleLogin } from '@react-oauth/google'
import { googleLogin, getActiveEvent } from '../api/client'
import { useAuth } from '../context/AuthContext'

export default function Home() {
  const { login, user, isAdmin } = useAuth()
  const navigate = useNavigate()
  const [event, setEvent] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (user) navigate(isAdmin ? '/admin' : '/dashboard', { replace: true })
  }, [user])

  useEffect(() => {
    getActiveEvent().then(r => setEvent(r.data)).catch(() => {})
  }, [])

  const handleGoogleLogin = useGoogleLogin({
    onSuccess: async (tokenResponse) => {
      setLoading(true)
      setError(null)
      try {
        // Exchange access token for user info, then get ID token
        const res = await googleLogin(tokenResponse.access_token)
        login(res.data.user, res.data.token)
        navigate(res.data.user.role === 'admin' ? '/admin' : '/dashboard')
      } catch (err) {
        setError(err.response?.data?.detail ?? 'Login failed. Please try again.')
      } finally {
        setLoading(false)
      }
    },
    onError: () => setError('Google login was cancelled or failed.'),
  })

  const timeline = event?.timeline || {}

  return (
    <div className="min-h-[80vh] flex flex-col items-center justify-center">
      {/* Hero */}
      <div className="text-center space-y-4 max-w-2xl">
        <div className="inline-block px-4 py-1 bg-brand-900 border border-brand-700 rounded-full text-brand-300 text-xs font-medium tracking-widest uppercase mb-2">
          Women in Tech · {event?.year ?? 2026}
        </div>
        <h1 className="text-6xl font-bold text-white leading-tight">
          Welcome to<br />
          <span className="text-brand-400">Girl Geeks {event?.year ?? 2026}</span>
        </h1>
        <p className="text-slate-400 text-lg max-w-lg mx-auto">
          {event?.description ?? 'The premier hackathon for women in technology. Build, innovate, and inspire.'}
        </p>

        {/* Login */}
        <div className="pt-4 space-y-3">
          <button
            onClick={() => handleGoogleLogin()}
            disabled={loading}
            className="inline-flex items-center gap-3 px-8 py-3 bg-white hover:bg-slate-100 disabled:bg-slate-200 text-slate-900 font-semibold rounded-xl transition-colors shadow-lg"
          >
            <svg className="w-5 h-5" viewBox="0 0 24 24">
              <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/>
              <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/>
              <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"/>
              <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"/>
            </svg>
            {loading ? 'Signing in…' : 'Continue with Google'}
          </button>

          {error && <p className="text-red-400 text-sm">{error}</p>}

          <p className="text-slate-600 text-xs">
            Sign in as applicant or admin · First login creates your account
          </p>
        </div>
      </div>

      {/* Timeline */}
      {Object.keys(timeline).length > 0 && (
        <div className="mt-16 w-full max-w-3xl">
          <h2 className="text-center text-slate-500 text-xs uppercase tracking-widest mb-6">Event Timeline</h2>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            {[
              { key: 'registration_open', label: 'Registration Opens' },
              { key: 'registration_close', label: 'Registration Closes' },
              { key: 'submission_close', label: 'Submission Deadline' },
              { key: 'results_date', label: 'Results' },
            ].filter(({ key }) => timeline[key]).map(({ key, label }) => (
              <div key={key} className="bg-slate-900 border border-slate-800 rounded-xl p-4 text-center">
                <div className="text-brand-400 font-semibold text-sm">
                  {new Date(timeline[key]).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' })}
                </div>
                <div className="text-slate-500 text-xs mt-1">{label}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Feature pills */}
      <div className="mt-10 flex flex-wrap justify-center gap-2">
        {['AI Evaluation', 'Plagiarism Detection', 'Automated Pipeline', 'Judge Override', 'Live Dashboard'].map(f => (
          <span key={f} className="px-3 py-1 bg-slate-900 border border-slate-800 rounded-full text-slate-400 text-xs">{f}</span>
        ))}
      </div>
    </div>
  )
}
