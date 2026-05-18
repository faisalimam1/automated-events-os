import { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { getSubmissionStatus } from '../../api/client'
import StatusBadge from '../../components/StatusBadge'

const STAGES = ['received', 'extracting', 'extracted', 'evaluated']

function StageTracker({ current }) {
  const labels = ['Received', 'Extracting', 'Extracted', 'Evaluated']
  const idx = STAGES.indexOf(current)

  return (
    <div className="flex items-center gap-2">
      {labels.map((label, i) => (
        <div key={label} className="flex items-center gap-2">
          <div className={`flex items-center gap-1.5 text-sm ${i <= idx ? 'text-brand-400' : 'text-slate-600'}`}>
            <div className={`w-2 h-2 rounded-full ${i < idx ? 'bg-brand-400' : i === idx ? 'bg-brand-400 animate-pulse' : 'bg-slate-700'}`} />
            {label}
          </div>
          {i < labels.length - 1 && (
            <div className={`h-px w-8 ${i < idx ? 'bg-brand-400' : 'bg-slate-700'}`} />
          )}
        </div>
      ))}
    </div>
  )
}

export default function TrackSubmission() {
  const { id } = useParams()
  const [status, setStatus] = useState(null)
  const [error, setError] = useState(null)

  const fetch = async () => {
    try {
      const res = await getSubmissionStatus(id)
      setStatus(res.data)
    } catch (err) {
      setError(err.response?.data?.detail ?? 'Could not load submission status.')
    }
  }

  useEffect(() => {
    fetch()
    // Poll every 5s while still processing
    const interval = setInterval(() => {
      if (status?.submission_status === 'evaluated') return
      fetch()
    }, 5000)
    return () => clearInterval(interval)
  }, [id, status?.submission_status])

  if (error) {
    return (
      <div className="max-w-lg mx-auto bg-red-950 border border-red-800 text-red-300 rounded-lg p-6">
        {error}
      </div>
    )
  }

  if (!status) {
    return <div className="text-slate-500 text-sm">Loading…</div>
  }

  const done = status.submission_status === 'evaluated'
  const failed = status.submission_status.includes('failed')

  return (
    <div className="max-w-lg mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Tracking Submission #{id}</h1>
        <p className="text-slate-400 mt-1 text-sm">This page auto-refreshes every 5 seconds.</p>
      </div>

      <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 space-y-5">
        <div className="flex items-start justify-between">
          <div>
            <div className="font-semibold text-white text-lg">{status.team_name}</div>
            <div className="text-slate-500 text-sm">{status.team_email}</div>
          </div>
          <StatusBadge status={status.submission_status} />
        </div>

        <div className="text-sm text-slate-400">
          Event: <span className="text-white">{status.event_name}</span>
        </div>

        {!failed && <StageTracker current={status.submission_status} />}

        {failed && (
          <div className="bg-red-950 border border-red-800 text-red-300 text-sm rounded-lg px-4 py-3">
            {status.stage} — please contact the organizer.
          </div>
        )}

        {done && status.final_score !== null && (
          <div className="bg-brand-950 border border-brand-800 rounded-lg p-4 text-center space-y-1">
            <div className="text-slate-400 text-xs uppercase tracking-wider">Final Score</div>
            <div className="text-4xl font-bold text-brand-300">{status.final_score}<span className="text-xl text-slate-500">/100</span></div>
            <div className="text-slate-500 text-xs">Evaluated at {new Date(status.evaluated_at).toLocaleString()}</div>
          </div>
        )}

        {done && (
          <div className="text-center">
            <p className="text-slate-400 text-sm">Your submission has been evaluated.</p>
          </div>
        )}
      </div>

      <Link to="/submit" className="block text-center text-sm text-slate-500 hover:text-slate-300 transition-colors">
        ← Submit another project
      </Link>
    </div>
  )
}
