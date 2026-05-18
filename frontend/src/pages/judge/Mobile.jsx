import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import {
  getEvaluation, judgePrecedents, listEvaluations, listSubmissions, overrideScores,
} from '../../api/client'

/**
 * Stripped-down, mobile-first judge view: one submission at a time,
 * scores stacked vertically, big tap targets, swipe-style next/prev.
 *
 * Loads a list of evaluation-ready submissions on mount, walks through
 * them via index. Each tap saves immediately (no global "save" step).
 */
const CRITERIA = [
  'innovation',
  'problem_solution_fit',
  'technical_depth',
  'presentation_clarity',
  'feasibility_impact',
  'demo_quality',
]

export default function JudgeMobile() {
  const { t } = useTranslation()
  const [queue, setQueue] = useState([])
  const [idx, setIdx] = useState(0)
  const [evaluation, setEvaluation] = useState(null)
  const [precedents, setPrecedents] = useState(null)
  const [saving, setSaving] = useState(false)

  // 1. Pull the queue of submissions that have an evaluation row.
  useEffect(() => {
    (async () => {
      const [subs, evals] = await Promise.all([listSubmissions(), listEvaluations()])
      const evalIds = new Set(evals.data.map((e) => e.submission_id))
      setQueue(subs.data.filter((s) => evalIds.has(s.id)))
    })()
  }, [])

  // 2. Load the current submission's evaluation + RAG precedents.
  useEffect(() => {
    if (queue.length === 0) return
    const sub = queue[idx]
    if (!sub) return
    (async () => {
      const [evalRes, ragRes] = await Promise.all([
        getEvaluation(sub.id),
        judgePrecedents(sub.id, 3).catch(() => ({ data: null })),
      ])
      setEvaluation(evalRes.data)
      setPrecedents(ragRes.data)
    })()
  }, [idx, queue])

  const onScore = async (criterion, value) => {
    if (!evaluation) return
    setSaving(true)
    try {
      const res = await overrideScores(evaluation.submission_id, {
        [`override_${criterion}`]: value,
      })
      setEvaluation(res.data)
    } finally {
      setSaving(false)
    }
  }

  if (queue.length === 0) return <main className="p-6">{t('common.loading')}</main>
  if (!evaluation) return <main className="p-6">{t('common.loading')}</main>

  const sub = queue[idx]

  return (
    <main className="p-4 max-w-md mx-auto" aria-labelledby="jm-title">
      <header className="flex justify-between items-center mb-4">
        <button
          onClick={() => setIdx((i) => Math.max(0, i - 1))}
          disabled={idx === 0}
          aria-label={t('judge.prev')}
          className="px-3 py-2 bg-gray-200 rounded disabled:opacity-40"
        >
          ←
        </button>
        <h1 id="jm-title" className="font-bold text-lg truncate">{sub.team_name}</h1>
        <button
          onClick={() => setIdx((i) => Math.min(queue.length - 1, i + 1))}
          disabled={idx === queue.length - 1}
          aria-label={t('judge.next')}
          className="px-3 py-2 bg-gray-200 rounded disabled:opacity-40"
        >
          →
        </button>
      </header>

      {evaluation.needs_review && (
        <p role="status" className="bg-amber-100 text-amber-900 px-3 py-2 rounded mb-3">
          ⚠ {t('judge.needsReview')}
        </p>
      )}

      <div className="text-3xl font-bold mb-4 text-center">{evaluation.final_score.toFixed(1)}</div>

      {CRITERIA.map((c) => {
        const current = evaluation[c]
        return (
          <fieldset key={c} className="mb-4 border rounded p-3">
            <legend className="text-sm font-semibold capitalize">{c.replace(/_/g, ' ')}</legend>
            <p className="text-xs text-gray-600 mb-2">{evaluation[`${c}_reason`]}</p>
            <div className="flex gap-1 flex-wrap">
              {Array.from({ length: 11 }, (_, n) => (
                <button
                  key={n}
                  onClick={() => onScore(c, n)}
                  disabled={saving}
                  aria-pressed={current === n}
                  aria-label={`Score ${c.replace(/_/g, ' ')} as ${n}`}
                  className={`w-9 h-9 rounded ${
                    current === n ? 'bg-purple-600 text-white' : 'bg-gray-100'
                  }`}
                >
                  {n}
                </button>
              ))}
            </div>
          </fieldset>
        )
      })}

      {precedents && (
        <section className="mt-6 border-t pt-4" aria-labelledby="precedents-h">
          <h2 id="precedents-h" className="font-semibold mb-2">Precedents</h2>
          <p className="text-sm text-gray-700 whitespace-pre-line">{precedents.summary}</p>
        </section>
      )}
    </main>
  )
}
