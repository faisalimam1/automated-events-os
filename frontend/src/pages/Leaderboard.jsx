import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { getLeaderboard } from '../api/client'

/**
 * Public, read-only leaderboard for the event-day reveal screen.
 * Auto-refreshes every 5s while unfrozen; stops polling when frozen.
 */
export default function Leaderboard() {
  const { event } = useParams()
  const { t } = useTranslation()
  const [data, setData] = useState({ entries: [], frozen: false })
  const [error, setError] = useState(null)

  useEffect(() => {
    let alive = true
    let timer

    const tick = async () => {
      try {
        const res = await getLeaderboard(event)
        if (!alive) return
        setData(res.data)
        if (!res.data.frozen) timer = setTimeout(tick, 5000)
      } catch (err) {
        if (alive) setError(err.message)
      }
    }
    tick()
    return () => { alive = false; clearTimeout(timer) }
  }, [event])

  if (error) return <main className="p-8" role="alert">{error}</main>

  return (
    <main className="p-8 max-w-4xl mx-auto" aria-labelledby="lb-title">
      <h1 id="lb-title" className="text-3xl font-bold mb-4">
        {t('leaderboard.title')} — {event}
      </h1>
      {data.frozen && (
        <p className="mb-4 text-amber-700 bg-amber-100 px-4 py-2 rounded" role="status">
          {t('leaderboard.frozen')}
        </p>
      )}
      <table className="w-full text-left">
        <caption className="sr-only">{t('leaderboard.title')}</caption>
        <thead>
          <tr className="border-b">
            <th scope="col" className="py-2 w-16">{t('leaderboard.rank')}</th>
            <th scope="col" className="py-2">{t('leaderboard.team')}</th>
            <th scope="col" className="py-2 text-right">{t('leaderboard.score')}</th>
          </tr>
        </thead>
        <tbody>
          {data.entries.length === 0 && (
            <tr><td colSpan={3} className="py-6 text-gray-500">{t('leaderboard.noEntries')}</td></tr>
          )}
          {data.entries.map((row) => (
            <tr key={row.submission_id} className="border-b last:border-0">
              <td className="py-2 font-mono">{row.rank}</td>
              <td className="py-2">{row.team_name}</td>
              <td className="py-2 text-right font-semibold">{row.final_score.toFixed(1)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </main>
  )
}
