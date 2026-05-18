import { useState } from 'react'
import { useSearchParams, useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { resetPassword } from '../../api/client'

export default function ResetPassword() {
  const { t } = useTranslation()
  const [params] = useSearchParams()
  const nav = useNavigate()
  const token = params.get('token') || ''
  const [pw, setPw] = useState('')
  const [error, setError] = useState(null)

  const onSubmit = async (e) => {
    e.preventDefault()
    try {
      await resetPassword(token, pw)
      nav('/?reset=ok', { replace: true })
    } catch (err) {
      setError(err?.response?.data?.detail ?? err.message)
    }
  }

  if (!token) return <main className="p-8">Missing token.</main>

  return (
    <main className="p-8 max-w-md mx-auto">
      <h1 className="text-2xl font-bold mb-4">{t('auth.resetPassword')}</h1>
      <form onSubmit={onSubmit} className="space-y-3">
        <label className="block">
          <span className="text-sm">{t('auth.newPassword')}</span>
          <input
            type="password"
            required
            minLength={8}
            value={pw}
            onChange={(e) => setPw(e.target.value)}
            className="w-full border rounded px-3 py-2 mt-1"
          />
        </label>
        {error && <p role="alert" className="text-red-600 text-sm">{error}</p>}
        <button type="submit" className="bg-purple-600 text-white px-4 py-2 rounded w-full">
          {t('common.submit')}
        </button>
      </form>
    </main>
  )
}
