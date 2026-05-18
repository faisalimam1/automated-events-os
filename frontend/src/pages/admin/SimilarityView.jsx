import { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { getSimilarityReports } from '../../api/client'
import StatusBadge from '../../components/StatusBadge'

function SimilarityBar({ score }) {
  const pct = Math.round(score * 100)
  const color =
    score >= 0.85 ? 'bg-red-500' :
    score >= 0.70 ? 'bg-yellow-500' :
    'bg-green-500'
  return (
    <div className="flex items-center gap-2">
      <div className="flex-1 h-1.5 bg-slate-700 rounded-full overflow-hidden">
        <div className={`h-full rounded-full ${color}`} style={{ width: `${pct}%` }} />
      </div>
      <span className="text-xs text-slate-400 w-9 text-right">{pct}%</span>
    </div>
  )
}

export default function SimilarityView() {
  const { event } = useParams()
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    getSimilarityReports(event)
      .then((res) => setData(res.data))
      .catch((err) => setError(err.response?.data?.detail ?? 'No reports found.'))
  }, [event])

  if (error) return (
    <div className="max-w-2xl mx-auto space-y-4">
      <Link to="/admin" className="text-slate-500 hover:text-white text-sm transition-colors">← Back</Link>
      <div className="bg-red-950 border border-red-800 text-red-300 text-sm rounded-lg p-4">{error}</div>
    </div>
  )

  if (!data) return <div className="text-slate-500 text-sm">Loading…</div>

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <Link to="/admin" className="text-slate-500 hover:text-white transition-colors text-sm">← Back</Link>
        <h1 className="text-2xl font-bold text-white">Similarity Report</h1>
        <span className="text-slate-500 text-sm">— {event}</span>
      </div>

      {/* Summary */}
      <div className="grid grid-cols-4 gap-4">
        {[
          { label: 'Total Pairs', value: data.total_pairs },
          { label: 'Flagged', value: data.flagged, cls: data.flagged > 0 ? 'text-red-400' : 'text-white' },
          { label: 'Warnings', value: data.warnings, cls: data.warnings > 0 ? 'text-yellow-400' : 'text-white' },
          { label: 'Clean', value: data.clean, cls: 'text-green-400' },
        ].map(({ label, value, cls = 'text-white' }) => (
          <div key={label} className="bg-slate-900 border border-slate-800 rounded-xl p-4 text-center">
            <div className={`text-3xl font-bold ${cls}`}>{value}</div>
            <div className="text-slate-500 text-xs mt-1">{label}</div>
          </div>
        ))}
      </div>

      {/* Pairs table */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden">
        <div className="px-5 py-3 border-b border-slate-800 text-sm font-semibold text-white">
          All Pairs — sorted by similarity
        </div>
        <table className="w-full text-sm">
          <thead>
            <tr className="text-slate-500 text-xs border-b border-slate-800">
              <th className="text-left px-5 py-2.5">Team A</th>
              <th className="text-left px-5 py-2.5">Team B</th>
              <th className="text-left px-5 py-2.5 w-32">PPT</th>
              <th className="text-left px-5 py-2.5 w-32">Transcript</th>
              <th className="text-left px-5 py-2.5 w-32">Combined</th>
              <th className="text-left px-5 py-2.5">Verdict</th>
            </tr>
          </thead>
          <tbody>
            {data.reports.map((r) => (
              <tr key={r.id} className="border-b border-slate-800 last:border-0 hover:bg-slate-800/50 transition-colors">
                <td className="px-5 py-3 font-medium text-white">{r.team_name_a}</td>
                <td className="px-5 py-3 font-medium text-white">{r.team_name_b}</td>
                <td className="px-5 py-3"><SimilarityBar score={r.ppt_similarity} /></td>
                <td className="px-5 py-3"><SimilarityBar score={r.transcript_similarity} /></td>
                <td className="px-5 py-3"><SimilarityBar score={r.combined_similarity} /></td>
                <td className="px-5 py-3"><StatusBadge status={r.verdict} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
