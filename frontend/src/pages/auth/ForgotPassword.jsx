import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { requestPasswordReset } from '../../api/client'

export default function ForgotPassword() {
  const { t } = useTranslation()
  const [email, setEmail] = useState('')
  const [sent, setSent] = useState(false)

  const onSubmit = async (e) => {
    e.preventDefault()
    await requestPasswordReset(email)
    setSent(true)
  }

  return (
    <main className="p-8 max-w-md mx-auto">
      <h1 className="text-2xl font-bold mb-4">{t('auth.forgotPassword')}</h1>
      {sent ? (
        <p role="status" className="text-green-700">
          If an account exists, we just emailed a reset link.
        </p>
      ) : (
        <form onSubmit={onSubmit} className="space-y-3">
          <label className="block">
            <span className="text-sm">{t('auth.email')}</span>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full border rounded px-3 py-2 mt-1"
            />
          </label>
          <button
            type="submit"
            className="bg-purple-600 text-white px-4 py-2 rounded w-full"
          >
            {t('auth.resetPassword')}
          </button>
        </form>
      )}
    </main>
  )
}
