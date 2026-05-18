import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { updateMentorProfile } from '../../api/client'

export default function MentorProfile() {
  const { t } = useTranslation()
  const [bio, setBio] = useState('')
  const [skills, setSkills] = useState('')
  const [saved, setSaved] = useState(false)

  const onSubmit = async (e) => {
    e.preventDefault()
    const list = skills.split(',').map((s) => s.trim()).filter(Boolean)
    await updateMentorProfile({ bio, skills: list })
    setSaved(true)
  }

  return (
    <main className="p-8 max-w-2xl mx-auto">
      <h1 className="text-2xl font-bold mb-4">{t('mentor.title')}</h1>
      <form onSubmit={onSubmit} className="space-y-3">
        <label className="block">
          <span className="text-sm">{t('mentor.bio')}</span>
          <textarea
            rows={4}
            value={bio}
            onChange={(e) => setBio(e.target.value)}
            className="w-full border rounded px-3 py-2 mt-1"
          />
        </label>
        <label className="block">
          <span className="text-sm">{t('mentor.skills')}</span>
          <input
            type="text"
            value={skills}
            onChange={(e) => setSkills(e.target.value)}
            placeholder="React, TypeScript, healthcare data, …"
            className="w-full border rounded px-3 py-2 mt-1"
          />
        </label>
        <button type="submit" className="bg-purple-600 text-white px-4 py-2 rounded">
          {t('common.save')}
        </button>
        {saved && <p role="status" className="text-green-700">{t('mentor.saved')}</p>}
      </form>
    </main>
  )
}
