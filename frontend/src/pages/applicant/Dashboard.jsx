import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'
import { getMyTeam, getSubmission } from '../../api/client'
import StatusBadge from '../../components/StatusBadge'

export default function ApplicantDashboard() {
  const { user } = useAuth()
  const [team, setTeam] = useState(null)
  const [submission, setSubmission] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([
      getMyTeam().then(r => setTeam(r.data)).catch(() => {}),
    ]).finally(() => setLoading(false))
  }, [])

  if (loading) return <div className="text-slate-500 text-sm">Loading…</div>

  const statusColor = {
    draft: 'text-slate-400',
    pending_review: 'text-yellow-400',
    approved: 'text-green-400',
    rejected: 'text-red-400',
  }

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Welcome, {user?.name?.split(' ')[0]} 👋</h1>
        <p className="text-slate-400 text-sm mt-1">Girl Geeks 2026 — Applicant Dashboard</p>
      </div>

      {/* Team status card */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="font-semibold text-white">Team Registration</h2>
          {team && <StatusBadge status={team.status} />}
        </div>

        {!team ? (
          <div className="space-y-3">
            <p className="text-slate-400 text-sm">You haven't registered a team yet.</p>
            <Link
              to="/team/register"
              className="inline-block px-5 py-2.5 bg-brand-600 hover:bg-brand-700 text-white font-medium rounded-lg text-sm transition-colors"
            >
              Register Your Team →
            </Link>
          </div>
        ) : (
          <div className="space-y-3">
            <div className="grid grid-cols-2 gap-3 text-sm">
              <div>
                <div className="text-slate-500 text-xs">Team Name</div>
                <div className="text-white font-medium">{team.team_name}</div>
              </div>
              <div>
                <div className="text-slate-500 text-xs">Members</div>
                <div className="text-white font-medium">{team.members?.length ?? 0}</div>
              </div>
            </div>

            {team.admin_feedback && (
              <div className="bg-brand-950 border border-brand-800 rounded-lg px-4 py-3 text-sm text-brand-300">
                <span className="font-medium">Admin feedback:</span> {team.admin_feedback}
              </div>
            )}

            {!team.locked_at && (
              <Link to="/team/register" className="text-brand-400 hover:text-brand-300 text-sm transition-colors">
                Edit team details →
              </Link>
            )}
          </div>
        )}
      </div>

      {/* Project submission card */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 space-y-4">
        <h2 className="font-semibold text-white">Project Submission</h2>

        {team?.status !== 'approved' ? (
          <p className="text-slate-500 text-sm">
            {!team
              ? 'Register and get your team approved first.'
              : team.status === 'pending_review'
              ? 'Waiting for admin approval before you can submit.'
              : team.status === 'rejected'
              ? 'Your team was not approved. Contact the organizer.'
              : 'Complete team registration first.'}
          </p>
        ) : (
          <div className="space-y-3">
            <p className="text-slate-400 text-sm">Your team is approved! Submit your project below.</p>
            <Link
              to="/submit"
              className="inline-block px-5 py-2.5 bg-brand-600 hover:bg-brand-700 text-white font-medium rounded-lg text-sm transition-colors"
            >
              Submit Project →
            </Link>
          </div>
        )}
      </div>

      {/* Pipeline steps */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-6">
        <h2 className="font-semibold text-white mb-4">Your Progress</h2>
        <div className="space-y-3">
          {[
            { label: 'Register Team', done: !!team, link: '/team/register' },
            { label: 'Admin Approval', done: team?.status === 'approved', pending: team?.status === 'pending_review' },
            { label: 'Submit Project', done: false },
            { label: 'AI Evaluation', done: false },
          ].map(({ label, done, pending, link }) => (
            <div key={label} className="flex items-center gap-3">
              <div className={`w-5 h-5 rounded-full flex items-center justify-center text-xs flex-shrink-0
                ${done ? 'bg-green-500 text-white' : pending ? 'bg-yellow-500 text-white' : 'bg-slate-700 text-slate-500'}`}>
                {done ? '✓' : pending ? '…' : '○'}
              </div>
              <span className={`text-sm ${done ? 'text-white' : 'text-slate-500'}`}>{label}</span>
              {link && !done && (
                <Link to={link} className="ml-auto text-xs text-brand-400 hover:text-brand-300">Start →</Link>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
