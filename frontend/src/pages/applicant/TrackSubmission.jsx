import { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { getSubmissionStatus } from '../../api/client'
import StatusBadge from '../../components/StatusBadge'

const STAGES = ['received', 'extracting', 'extracted', 'evaluated']

export default function TrackSubmission() {
  const { id } = useParams()
  const [status, setStatus] = useState(null)
  const [error, setError] = useState(null)

  const fetchStatus = async () => {
    try {
      const res = await getSubmissionStatus(id)
      setStatus(res.data)
    } catch (err) {
      setError(err.response?.data?.detail ?? 'Could not load status.')
    }
  }

  useEffect(() => {
    fetchStatus()
    const interval = setInterval(fetchStatus, 5000)
    return () => clearInterval(interval)
  }, [id])

  if (error) return <div className="max-w-md mx-auto bg-red-950 border border-red-800 text-red-300 rounded-lg p-5 text-sm">{error}</div>
  if (!status) return <div className="text-slate-500 text-sm">Loading…</div>

  const idx = STAGES.indexOf(status.submission_status)
  const done = status.submission_status === 'evaluated'

  return (
    <div className="max-w-lg mx-auto space-y-6">
      <h1 className="text-2xl font-bold text-white">Tracking Submission #{id}</h1>

      <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 space-y-5">
        <div className="flex items-start justify-between">
          <div>
            <div className="font-semibold text-white">{status.team_name}</div>
            <div className="text-slate-500 text-xs">{status.event_name}</div>
          </div>
          <StatusBadge status={status.submission_status} />
        </div>

        {/* Stage tracker */}
        <div className="space-y-2">
          {['Received', 'Extracting', 'Extracted', 'Evaluated'].map((label, i) => (
            <div key={label} className="flex items-center gap-3">
              <div className={`w-4 h-4 rounded-full flex-shrink-0 ${i < idx ? 'bg-brand-500' : i === idx ? 'bg-brand-400 animate-pulse' : 'bg-slate-700'}`} />
              <span className={`text-sm ${i <= idx ? 'text-white' : 'text-slate-600'}`}>{label}</span>
            </div>
          ))}
        </div>

        {done && status.final_score !== null && (
          <div className="bg-brand-950 border border-brand-800 rounded-lg p-4 text-center">
            <div className="text-xs text-slate-400 uppercase tracking-wider mb-1">Final Score</div>
            <div className="text-4xl font-bold text-brand-300">{status.final_score}<span className="text-lg text-slate-500">/100</span></div>
          </div>
        )}
      </div>

      <Link to="/dashboard" className="block text-center text-sm text-slate-500 hover:text-slate-300 transition-colors">← Back to Dashboard</Link>
    </div>
  )
}
