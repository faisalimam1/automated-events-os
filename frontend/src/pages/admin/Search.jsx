import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { semanticSearch } from '../../api/client'

/**
 * Semantic search over past + current submissions. Visible to judges + admins.
 */
export default function AdminSearch() {
  const { t } = useTranslation()
  const [query, setQuery] = useState('')
  const [hits, setHits] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const onSubmit = async (e) => {
    e.preventDefault()
    if (!query.trim()) return
    setLoading(true); setError(null)
    try {
      const res = await semanticSearch(query, { top_k: 15 })
      setHits(res.data)
    } catch (err) {
      setError(err?.response?.data?.detail ?? err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="p-8 max-w-4xl mx-auto">
      <h1 className="text-2xl font-bold mb-4">{t('search.title')}</h1>
      <form onSubmit={onSubmit} className="flex gap-2 mb-6">
        <label htmlFor="q" className="sr-only">{t('common.search')}</label>
        <input
          id="q"
          type="search"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder={t('search.placeholder')}
          className="flex-1 border rounded px-3 py-2"
          aria-label={t('common.search')}
        />
        <button
          type="submit"
          disabled={loading}
          className="bg-purple-600 text-white px-4 py-2 rounded disabled:opacity-50"
        >
          {loading ? t('common.loading') : t('common.search')}
        </button>
      </form>

      {error && <p role="alert" className="text-red-600 mb-4">{error}</p>}

      {hits.length === 0 && !loading && (
        <p className="text-gray-500">{t('search.noResults')}</p>
      )}

      <ol className="space-y-2">
        {hits.map((h) => (
          <li key={h.submission_id} className="border rounded p-3">
            <a href={`/admin/evaluation/${h.submission_id}`} className="font-semibold underline">
              Submission #{h.submission_id}
            </a>
            <span className="ml-2 text-sm text-gray-600">— {h.event_name}</span>
            <span className="ml-2 text-sm font-mono">{(h.score * 100).toFixed(1)}%</span>
          </li>
        ))}
      </ol>
    </main>
  )
}
