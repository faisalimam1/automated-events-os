import { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { getEvaluation, overrideScores } from '../../api/client'
import ScoreBar from '../../components/ScoreBar'

const CRITERIA = [
  { key: 'innovation',           label: 'Innovation' },
  { key: 'problem_solution_fit', label: 'Problem-Solution Fit' },
  { key: 'technical_depth',      label: 'Technical Depth' },
  { key: 'presentation_clarity', label: 'Presentation Clarity' },
  { key: 'feasibility_impact',   label: 'Feasibility & Impact' },
  { key: 'demo_quality',         label: 'Demo Quality' },
]

export default function EvaluationView() {
  const { id } = useParams()
  const [evaluation, setEvaluation] = useState(null)
  const [overrides, setOverrides] = useState({})
  const [judgeId, setJudgeId] = useState('')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState(null)
  const [saved, setSaved] = useState(false)

  useEffect(() => {
    getEvaluation(id).then((res) => setEvaluation(res.data))
  }, [id])

  const handleOverride = async () => {
    const payload = {}
    for (const [k, v] of Object.entries(overrides)) {
      if (v !== '') payload[`override_${k}`] = Number(v)
    }
    if (!Object.keys(payload).length) return
    payload.overridden_by = judgeId || 'judge'

    setSaving(true)
    setError(null)
    try {
      const res = await overrideScores(id, payload)
      setEvaluation(res.data)
      setOverrides({})
      setSaved(true)
      setTimeout(() => setSaved(false), 3000)
    } catch (err) {
      setError(err.response?.data?.detail ?? 'Override failed.')
    } finally {
      setSaving(false)
    }
  }

  if (!evaluation) return <div className="text-slate-500 text-sm">Loading…</div>

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div className="flex items-center gap-3">
        <Link to="/admin/submissions" className="text-slate-500 hover:text-white transition-colors text-sm">
          ← Back
        </Link>
        <h1 className="text-2xl font-bold text-white">Evaluation #{evaluation.submission_id}</h1>
      </div>

      {/* Score summary */}
      <div className="grid grid-cols-2 gap-4">
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 text-center">
          <div className="text-slate-400 text-xs uppercase tracking-wider mb-1">Final Score</div>
          <div className="text-5xl font-bold text-brand-300">{evaluation.final_score}</div>
          <div className="text-slate-500 text-xs mt-1">out of 100</div>
        </div>
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-2 text-sm">
          <div className="flex justify-between text-slate-400">
            <span>AI Total</span><span className="text-white">{evaluation.ai_total}/60</span>
          </div>
          <div className="flex justify-between text-slate-400">
            <span>Adjustment</span>
            <span className={evaluation.rule_adjustment >= 0 ? 'text-green-400' : 'text-red-400'}>
              {evaluation.rule_adjustment >= 0 ? '+' : ''}{evaluation.rule_adjustment}
            </span>
          </div>
          {evaluation.overridden_by && (
            <div className="text-xs text-brand-400 pt-1 border-t border-slate-700">
              Overridden by {evaluation.overridden_by}
            </div>
          )}
        </div>
      </div>

      {/* Per-criterion scores */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
        <h2 className="font-semibold text-white text-sm">Scores by Criterion</h2>
        {CRITERIA.map(({ key, label }) => (
          <div key={key} className="space-y-1">
            <ScoreBar
              label={label}
              score={evaluation[key]}
              overridden={evaluation[`${key}_overridden`]}
            />
            <p className="text-slate-500 text-xs pl-0.5">{evaluation[`${key}_reason`]}</p>
          </div>
        ))}
      </div>

      {/* Feedback */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
        <h2 className="font-semibold text-white text-sm">AI Feedback</h2>
        <p className="text-slate-300 text-sm">{evaluation.overall_feedback}</p>
        <div className="grid grid-cols-2 gap-4 text-sm">
          <div>
            <div className="text-green-400 font-medium mb-2">Strengths</div>
            <ul className="space-y-1">
              {evaluation.strengths.map((s, i) => (
                <li key={i} className="text-slate-400 flex gap-2"><span className="text-green-600">+</span>{s}</li>
              ))}
            </ul>
          </div>
          <div>
            <div className="text-yellow-400 font-medium mb-2">Improvements</div>
            <ul className="space-y-1">
              {evaluation.improvements.map((s, i) => (
                <li key={i} className="text-slate-400 flex gap-2"><span className="text-yellow-600">→</span>{s}</li>
              ))}
            </ul>
          </div>
        </div>
      </div>

      {/* Judge override */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
        <h2 className="font-semibold text-white text-sm">Judge Override</h2>
        <p className="text-slate-500 text-xs">Enter scores only for the criteria you want to change (0–10). Leave others blank.</p>

        <div className="grid grid-cols-2 gap-3">
          {CRITERIA.map(({ key, label }) => (
            <div key={key}>
              <label className="block text-xs text-slate-400 mb-1">{label}</label>
              <input
                type="number"
                min="0"
                max="10"
                placeholder={`AI: ${evaluation[key]}`}
                value={overrides[key] ?? ''}
                onChange={(e) => setOverrides({ ...overrides, [key]: e.target.value })}
                className="w-full bg-slate-800 border border-slate-700 rounded px-3 py-1.5 text-white text-sm placeholder-slate-600 focus:outline-none focus:border-brand-500"
              />
            </div>
          ))}
        </div>

        <div>
          <label className="block text-xs text-slate-400 mb-1">Judge Name / ID</label>
          <input
            placeholder="e.g. Judge Sarah"
            value={judgeId}
            onChange={(e) => setJudgeId(e.target.value)}
            className="w-full bg-slate-800 border border-slate-700 rounded px-3 py-1.5 text-white text-sm placeholder-slate-600 focus:outline-none focus:border-brand-500"
          />
        </div>

        {error && <div className="text-red-400 text-xs">{error}</div>}
        {saved && <div className="text-green-400 text-xs">Scores updated successfully.</div>}

        <button
          onClick={handleOverride}
          disabled={saving || !Object.values(overrides).some((v) => v !== '')}
          className="px-5 py-2 bg-brand-600 hover:bg-brand-700 disabled:bg-slate-700 disabled:text-slate-500 text-white text-sm font-medium rounded-lg transition-colors"
        >
          {saving ? 'Saving…' : 'Apply Overrides'}
        </button>
      </div>
    </div>
  )
}
