import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { getMyFeedback } from '../../api/client'

/**
 * Participant-facing feedback page. Shows the AI rubric + reasoning +
 * judge notes for the team's own submission.
 */
export default function Feedback() {
  const { id } = useParams()
  const { t } = useTranslation()
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    (async () => {
      try {
        const res = await getMyFeedback(id)
        setData(res.data)
      } catch (err) {
        setError(err?.response?.data?.detail ?? err.message)
      }
    })()
  }, [id])

  if (error) return <main className="p-8" role="alert">{error}</main>
  if (!data) return <main className="p-8">{t('common.loading')}</main>

  const criteria = [
    'innovation', 'problem_solution_fit', 'technical_depth',
    'presentation_clarity', 'feasibility_impact', 'demo_quality',
  ]

  return (
    <main className="p-8 max-w-2xl mx-auto" aria-labelledby="fb-title">
      <h1 id="fb-title" className="text-3xl font-bold mb-2">{t('feedback.title')}</h1>
      <p className="text-5xl font-bold my-6 text-purple-600">
        {data.final_score.toFixed(1)}
        <span className="text-2xl text-gray-500"> / 100</span>
        <span className="sr-only">{t('feedback.score')}</span>
      </p>

      <section className="mb-6" aria-labelledby="overall-h">
        <h2 id="overall-h" className="font-semibold mb-2">{t('feedback.overall')}</h2>
        <p className="text-gray-800 whitespace-pre-line">{data.overall_feedback}</p>
      </section>

      <section className="mb-6" aria-labelledby="strengths-h">
        <h2 id="strengths-h" className="font-semibold mb-2">{t('feedback.strengths')}</h2>
        <ul className="list-disc pl-6">
          {data.strengths.map((s, i) => <li key={i}>{s}</li>)}
        </ul>
      </section>

      <section className="mb-6" aria-labelledby="improvements-h">
        <h2 id="improvements-h" className="font-semibold mb-2">{t('feedback.improvements')}</h2>
        <ul className="list-disc pl-6">
          {data.improvements.map((s, i) => <li key={i}>{s}</li>)}
        </ul>
      </section>

      <section aria-labelledby="rubric-h">
        <h2 id="rubric-h" className="font-semibold mb-2">Per-criterion</h2>
        <dl className="space-y-3">
          {criteria.map((c) => (
            <div key={c} className="border rounded p-3">
              <dt className="font-medium capitalize">
                {c.replace(/_/g, ' ')} — {data[c]}/10
                {data[`${c}_overridden`] && (
                  <span className="ml-2 text-xs text-amber-700">(judge override)</span>
                )}
              </dt>
              <dd className="text-sm text-gray-700 mt-1">{data[`${c}_reason`]}</dd>
            </div>
          ))}
        </dl>
      </section>
    </main>
  )
}
