import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { getMyTeam, submitTeamForReview } from '../../api/client'

export default function TeamReview() {
  const navigate = useNavigate()
  const [team, setTeam] = useState(null)
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState(null)
  const [done, setDone] = useState(false)

  useEffect(() => {
    getMyTeam()
      .then(r => { if (r.data) setTeam(r.data) })
      .catch(() => {})
      .finally(() => setLoading(false))
  }, [])

  const handleConfirm = async () => {
    setSubmitting(true)
    setError(null)
    try {
      await submitTeamForReview(team.id)
      setDone(true)
    } catch (err) {
      setError(err.response?.data?.detail ?? 'Submission failed.')
    } finally {
      setSubmitting(false)
    }
  }

  if (loading) return <div className="text-slate-500 text-sm">Loading…</div>

  if (!team) return (
    <div className="max-w-lg mx-auto text-center space-y-4 py-10">
      <p className="text-slate-400">No team found. Register first.</p>
      <button onClick={() => navigate('/team/register')} className="px-5 py-2 bg-brand-600 text-white rounded-lg text-sm">Register Team</button>
    </div>
  )

  if (done || team.locked_at) return (
    <div className="max-w-lg mx-auto text-center space-y-6 py-10">
      <div className="text-5xl">🎉</div>
      <div>
        <h1 className="text-2xl font-bold text-white">Team Registered!</h1>
        <p className="text-slate-400 mt-2 text-sm">
          <span className="text-brand-400 font-semibold">{team.team_name}</span> has been submitted for admin review.
          You'll receive an email once it's approved.
        </p>
      </div>
      <button onClick={() => navigate('/dashboard')} className="px-6 py-2.5 bg-brand-600 hover:bg-brand-700 text-white font-medium rounded-lg text-sm transition-colors">
        Go to Dashboard
      </button>
    </div>
  )

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Review Your Team</h1>
        <p className="text-slate-400 text-sm mt-1">
          Once you confirm, your team details will be <span className="text-yellow-400">locked</span> and sent for admin review.
        </p>
      </div>

      <div className="bg-slate-900 border border-slate-800 rounded-xl divide-y divide-slate-800">
        <div className="px-5 py-4">
          <div className="text-slate-500 text-xs uppercase tracking-wider mb-1">Team Name</div>
          <div className="text-white font-semibold text-lg">{team.team_name}</div>
        </div>

        {team.members?.map((m, i) => (
          <div key={m.id} className="px-5 py-4">
            <div className="text-slate-500 text-xs uppercase tracking-wider mb-2">
              Member {i + 1} {m.is_lead && <span className="text-brand-400">· Lead</span>}
            </div>
            <div className="grid grid-cols-2 gap-x-6 gap-y-1 text-sm">
              <div><span className="text-slate-500">Name:</span> <span className="text-white">{m.name}</span></div>
              <div><span className="text-slate-500">Email:</span> <span className="text-white">{m.email}</span></div>
              <div><span className="text-slate-500">Phone:</span> <span className="text-white">{m.phone}</span></div>
              <div><span className="text-slate-500">USN:</span> <span className="text-white">{m.usn}</span></div>
              <div><span className="text-slate-500">Branch:</span> <span className="text-white">{m.branch}</span></div>
              <div><span className="text-slate-500">Semester:</span> <span className="text-white">{m.semester}</span></div>
              <div><span className="text-slate-500">Gender:</span> <span className="text-white">{m.gender}</span></div>
            </div>
          </div>
        ))}
      </div>

      {error && <div className="bg-red-950 border border-red-800 text-red-300 text-sm rounded-lg px-4 py-3">{error}</div>}

      <div className="flex gap-3">
        <button
          onClick={() => navigate('/team/register')}
          className="px-5 py-2.5 border border-slate-700 hover:border-slate-500 text-slate-300 text-sm rounded-lg transition-colors"
        >
          ← Edit Details
        </button>
        <button
          onClick={handleConfirm}
          disabled={submitting}
          className="flex-1 py-2.5 bg-brand-600 hover:bg-brand-700 disabled:bg-slate-700 text-white font-semibold text-sm rounded-lg transition-colors"
        >
          {submitting ? 'Submitting…' : 'Confirm & Submit for Review'}
        </button>
      </div>
    </div>
  )
}
