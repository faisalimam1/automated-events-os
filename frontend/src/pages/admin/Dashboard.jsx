import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { listAllTeams, listSubmissions, getActiveEvent } from '../../api/client'
import StatusBadge from '../../components/StatusBadge'

export default function AdminDashboard() {
  const [teams, setTeams] = useState([])
  const [submissions, setSubmissions] = useState([])
  const [event, setEvent] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([
      listAllTeams().then(r => setTeams(r.data)),
      listSubmissions().then(r => setSubmissions(r.data)),
      getActiveEvent().then(r => setEvent(r.data)).catch(() => {}),
    ]).finally(() => setLoading(false))
  }, [])

  if (loading) return <div className="text-slate-500 text-sm">Loading…</div>

  const pending = teams.filter(t => t.status === 'pending_review').length
  const approved = teams.filter(t => t.status === 'approved').length
  const rejected = teams.filter(t => t.status === 'rejected').length
  const evaluated = submissions.filter(s => s.status === 'evaluated').length

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Admin Dashboard</h1>
          <p className="text-slate-400 text-sm mt-0.5">{event?.name ?? 'Girl Geeks 2026'}</p>
        </div>
        <Link to="/admin/timeline" className="px-4 py-2 border border-slate-700 hover:border-brand-600 text-slate-300 hover:text-white text-sm rounded-lg transition-colors">
          Edit Timeline →
        </Link>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {[
          { label: 'Total Teams', value: teams.length, color: 'text-white' },
          { label: 'Pending Review', value: pending, color: pending > 0 ? 'text-yellow-400' : 'text-white' },
          { label: 'Approved', value: approved, color: 'text-green-400' },
          { label: 'Submissions', value: submissions.length, color: 'text-brand-400' },
        ].map(({ label, value, color }) => (
          <div key={label} className="bg-slate-900 border border-slate-800 rounded-xl p-4 text-center">
            <div className={`text-3xl font-bold ${color}`}>{value}</div>
            <div className="text-slate-500 text-xs mt-1">{label}</div>
          </div>
        ))}
      </div>

      {/* Pending teams alert */}
      {pending > 0 && (
        <div className="bg-yellow-950 border border-yellow-800 rounded-xl px-5 py-4 flex items-center justify-between">
          <p className="text-yellow-300 text-sm">
            <span className="font-semibold">{pending} team{pending > 1 ? 's' : ''}</span> waiting for review
          </p>
          <Link to="/admin/teams" className="text-yellow-400 hover:text-yellow-300 text-sm font-medium transition-colors">
            Review Now →
          </Link>
        </div>
      )}

      {/* Recent teams */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden">
        <div className="px-5 py-3 border-b border-slate-800 flex items-center justify-between">
          <span className="font-semibold text-white text-sm">Teams</span>
          <Link to="/admin/teams" className="text-brand-400 hover:text-brand-300 text-xs transition-colors">View all →</Link>
        </div>
        <table className="w-full text-sm">
          <thead>
            <tr className="text-slate-500 text-xs border-b border-slate-800">
              <th className="text-left px-5 py-2.5">Team</th>
              <th className="text-left px-5 py-2.5">Members</th>
              <th className="text-left px-5 py-2.5">Status</th>
              <th className="px-5 py-2.5" />
            </tr>
          </thead>
          <tbody>
            {teams.slice(0, 8).map(t => (
              <tr key={t.id} className="border-b border-slate-800 last:border-0 hover:bg-slate-800/50 transition-colors">
                <td className="px-5 py-3 font-medium text-white">{t.team_name}</td>
                <td className="px-5 py-3 text-slate-400">{t.members?.length ?? 0}</td>
                <td className="px-5 py-3"><StatusBadge status={t.status} /></td>
                <td className="px-5 py-3 text-right">
                  <Link to="/admin/teams" className="text-slate-500 hover:text-brand-400 text-xs transition-colors">View</Link>
                </td>
              </tr>
            ))}
            {teams.length === 0 && (
              <tr><td colSpan={4} className="px-5 py-6 text-center text-slate-600 text-sm">No teams registered yet</td></tr>
            )}
          </tbody>
        </table>
      </div>

      {/* Quick links */}
      <div className="grid grid-cols-2 gap-3">
        <Link to="/admin/submissions" className="bg-slate-900 border border-slate-800 hover:border-brand-700 rounded-xl p-4 transition-colors">
          <div className="text-2xl mb-1">📁</div>
          <div className="font-medium text-white text-sm">Submissions</div>
          <div className="text-slate-500 text-xs">{submissions.length} total · {evaluated} evaluated</div>
        </Link>
        <Link to={`/admin/similarity/Girl Geeks 2026`} className="bg-slate-900 border border-slate-800 hover:border-brand-700 rounded-xl p-4 transition-colors">
          <div className="text-2xl mb-1">🔍</div>
          <div className="font-medium text-white text-sm">Similarity Report</div>
          <div className="text-slate-500 text-xs">Plagiarism detection</div>
        </Link>
      </div>
    </div>
  )
}
