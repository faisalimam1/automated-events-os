import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { listSubmissions, runPipeline } from '../../api/client'
import StatusBadge from '../../components/StatusBadge'

export default function AdminSubmissions() {
  const [submissions, setSubmissions] = useState([])
  const [loading, setLoading] = useState(true)
  const [recovering, setRecovering] = useState(null)

  const load = () => listSubmissions().then(r => setSubmissions(r.data)).finally(() => setLoading(false))
  useEffect(() => { load() }, [])

  const handleRecover = async (id) => {
    setRecovering(id)
    try { await runPipeline(id); await load() }
    finally { setRecovering(null) }
  }

  if (loading) return <div className="text-slate-500 text-sm">Loading…</div>

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-white">All Submissions</h1>
        <span className="text-slate-500 text-sm">{submissions.length} total</span>
      </div>

      <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden">
        <table className="w-full text-sm">
          <thead>
            <tr className="text-slate-500 text-xs border-b border-slate-800">
              <th className="text-left px-5 py-3">ID</th>
              <th className="text-left px-5 py-3">Team</th>
              <th className="text-left px-5 py-3">Event</th>
              <th className="text-left px-5 py-3">Status</th>
              <th className="text-left px-5 py-3">Submitted</th>
              <th className="px-5 py-3" />
            </tr>
          </thead>
          <tbody>
            {submissions.map(s => (
              <tr key={s.id} className="border-b border-slate-800 last:border-0 hover:bg-slate-800/50 transition-colors">
                <td className="px-5 py-3 text-slate-500">#{s.id}</td>
                <td className="px-5 py-3">
                  <div className="font-medium text-white">{s.team_name}</div>
                  <div className="text-slate-500 text-xs">{s.team_email}</div>
                </td>
                <td className="px-5 py-3 text-slate-400 text-xs">{s.event_name}</td>
                <td className="px-5 py-3"><StatusBadge status={s.status} /></td>
                <td className="px-5 py-3 text-slate-500 text-xs">{new Date(s.submitted_at).toLocaleString()}</td>
                <td className="px-5 py-3 text-right space-x-3">
                  {s.status === 'evaluated' && (
                    <Link to={`/admin/evaluation/${s.id}`} className="text-brand-400 hover:text-brand-300 text-xs transition-colors">Scores →</Link>
                  )}
                  {s.status?.includes('failed') && (
                    <button onClick={() => handleRecover(s.id)} disabled={recovering === s.id}
                      className="text-yellow-400 hover:text-yellow-300 text-xs transition-colors disabled:opacity-50">
                      {recovering === s.id ? '…' : 'Retry'}
                    </button>
                  )}
                </td>
              </tr>
            ))}
            {submissions.length === 0 && (
              <tr><td colSpan={6} className="px-5 py-8 text-center text-slate-600 text-sm">No submissions yet</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
