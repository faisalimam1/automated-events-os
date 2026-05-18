import { useEffect, useState } from 'react'
import { listAllTeams, updateTeamStatus, sendTeamFeedback } from '../../api/client'
import StatusBadge from '../../components/StatusBadge'

export default function AdminTeams() {
  const [teams, setTeams] = useState([])
  const [loading, setLoading] = useState(true)
  const [expanded, setExpanded] = useState(null)
  const [feedback, setFeedback] = useState({})
  const [acting, setActing] = useState(null)
  const [filter, setFilter] = useState('all')

  const load = () => listAllTeams().then(r => setTeams(r.data)).finally(() => setLoading(false))
  useEffect(() => { load() }, [])

  const act = async (id, action) => {
    setActing(id)
    try {
      if (action === 'approve' || action === 'reject') {
        await updateTeamStatus(id, { status: action === 'approve' ? 'approved' : 'rejected', feedback: feedback[id] || null })
      } else if (action === 'feedback') {
        if (!feedback[id]) return
        await sendTeamFeedback(id, feedback[id])
      }
      await load()
      setFeedback(f => ({ ...f, [id]: '' }))
    } finally {
      setActing(null)
    }
  }

  const filtered = filter === 'all' ? teams : teams.filter(t => t.status === filter)

  if (loading) return <div className="text-slate-500 text-sm">Loading…</div>

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-white">All Teams</h1>
        <div className="flex gap-2">
          {['all', 'pending_review', 'approved', 'rejected', 'draft'].map(f => (
            <button key={f} onClick={() => setFilter(f)}
              className={`px-3 py-1 text-xs rounded-lg transition-colors ${filter === f ? 'bg-brand-700 text-white' : 'bg-slate-800 text-slate-400 hover:text-white'}`}>
              {f === 'all' ? 'All' : f === 'pending_review' ? 'Pending' : f.charAt(0).toUpperCase() + f.slice(1)}
              {f !== 'all' && ` (${teams.filter(t => t.status === f).length})`}
            </button>
          ))}
        </div>
      </div>

      <div className="space-y-3">
        {filtered.map(team => (
          <div key={team.id} className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden">
            {/* Header row */}
            <div
              className="px-5 py-4 flex items-center justify-between cursor-pointer hover:bg-slate-800/50 transition-colors"
              onClick={() => setExpanded(expanded === team.id ? null : team.id)}
            >
              <div className="flex items-center gap-4">
                <div>
                  <div className="font-semibold text-white">{team.team_name}</div>
                  <div className="text-slate-500 text-xs">{team.members?.length ?? 0} members</div>
                </div>
                <StatusBadge status={team.status} />
              </div>
              <span className="text-slate-600 text-xs">{expanded === team.id ? '▲' : '▼'}</span>
            </div>

            {/* Expanded details */}
            {expanded === team.id && (
              <div className="border-t border-slate-800 px-5 py-4 space-y-4">
                {/* Members table */}
                <table className="w-full text-xs">
                  <thead>
                    <tr className="text-slate-500 border-b border-slate-800">
                      <th className="text-left py-2">Name</th>
                      <th className="text-left py-2">Email</th>
                      <th className="text-left py-2">USN</th>
                      <th className="text-left py-2">Branch</th>
                      <th className="text-left py-2">Sem</th>
                      <th className="text-left py-2">Gender</th>
                    </tr>
                  </thead>
                  <tbody>
                    {team.members?.map(m => (
                      <tr key={m.id} className="border-b border-slate-800 last:border-0">
                        <td className="py-2 text-white">{m.name}{m.is_lead && <span className="ml-1 text-brand-400">★</span>}</td>
                        <td className="py-2 text-slate-400">{m.email}</td>
                        <td className="py-2 text-slate-400">{m.usn}</td>
                        <td className="py-2 text-slate-400">{m.branch}</td>
                        <td className="py-2 text-slate-400">{m.semester}</td>
                        <td className="py-2 text-slate-400">{m.gender}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>

                {/* Feedback + actions */}
                <div className="space-y-2">
                  <textarea
                    className="w-full bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-white text-sm placeholder-slate-500 focus:outline-none focus:border-brand-500 resize-none"
                    rows={2}
                    placeholder="Leave feedback or reason for rejection…"
                    value={feedback[team.id] ?? team.admin_feedback ?? ''}
                    onChange={e => setFeedback(f => ({ ...f, [team.id]: e.target.value }))}
                  />
                  <div className="flex gap-2">
                    {team.status !== 'approved' && (
                      <button onClick={() => act(team.id, 'approve')} disabled={acting === team.id}
                        className="px-4 py-1.5 bg-green-700 hover:bg-green-600 text-white text-xs rounded-lg transition-colors disabled:opacity-50">
                        ✓ Approve
                      </button>
                    )}
                    {team.status !== 'rejected' && (
                      <button onClick={() => act(team.id, 'reject')} disabled={acting === team.id}
                        className="px-4 py-1.5 bg-red-800 hover:bg-red-700 text-white text-xs rounded-lg transition-colors disabled:opacity-50">
                        ✗ Reject
                      </button>
                    )}
                    <button onClick={() => act(team.id, 'feedback')} disabled={acting === team.id || !feedback[team.id]}
                      className="px-4 py-1.5 border border-slate-600 hover:border-brand-500 text-slate-300 text-xs rounded-lg transition-colors disabled:opacity-40">
                      Send Feedback
                    </button>
                  </div>
                </div>
              </div>
            )}
          </div>
        ))}

        {filtered.length === 0 && (
          <div className="text-center text-slate-600 py-10 text-sm">No teams found for this filter.</div>
        )}
      </div>
    </div>
  )
}
