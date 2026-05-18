import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { submitTeam } from '../../api/client'

export default function Submit() {
  const navigate = useNavigate()
  const [form, setForm] = useState({ team_name: '', team_email: '', event_name: '' })
  const [pptFile, setPptFile] = useState(null)
  const [videoFile, setVideoFile] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError(null)
    setLoading(true)

    const data = new FormData()
    data.append('team_name', form.team_name)
    data.append('team_email', form.team_email)
    data.append('event_name', form.event_name)
    data.append('ppt_file', pptFile)
    data.append('video_file', videoFile)

    try {
      const res = await submitTeam(data)
      navigate(`/track/${res.data.id}`)
    } catch (err) {
      setError(err.response?.data?.detail ?? 'Submission failed. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  const inputCls =
    'w-full bg-slate-900 border border-slate-700 rounded-lg px-4 py-2.5 text-white placeholder-slate-500 focus:outline-none focus:border-brand-500 transition-colors'

  return (
    <div className="max-w-lg mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Submit Your Project</h1>
        <p className="text-slate-400 mt-1 text-sm">Upload your PPT and demo video. Evaluation runs automatically.</p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label className="block text-sm text-slate-400 mb-1">Team Name</label>
          <input
            required
            className={inputCls}
            placeholder="e.g. Team Alpha"
            value={form.team_name}
            onChange={(e) => setForm({ ...form, team_name: e.target.value })}
          />
        </div>

        <div>
          <label className="block text-sm text-slate-400 mb-1">Team Email</label>
          <input
            required
            type="email"
            className={inputCls}
            placeholder="team@example.com"
            value={form.team_email}
            onChange={(e) => setForm({ ...form, team_email: e.target.value })}
          />
        </div>

        <div>
          <label className="block text-sm text-slate-400 mb-1">Event Name</label>
          <input
            required
            className={inputCls}
            placeholder="e.g. HackHer 2025"
            value={form.event_name}
            onChange={(e) => setForm({ ...form, event_name: e.target.value })}
          />
        </div>

        <div>
          <label className="block text-sm text-slate-400 mb-1">PowerPoint File (.pptx)</label>
          <input
            required
            type="file"
            accept=".ppt,.pptx"
            className={`${inputCls} file:mr-3 file:py-1 file:px-3 file:rounded file:border-0 file:text-xs file:bg-brand-700 file:text-white cursor-pointer`}
            onChange={(e) => setPptFile(e.target.files[0])}
          />
        </div>

        <div>
          <label className="block text-sm text-slate-400 mb-1">Demo Video (.mp4, .mov, .webm)</label>
          <input
            required
            type="file"
            accept="video/*"
            className={`${inputCls} file:mr-3 file:py-1 file:px-3 file:rounded file:border-0 file:text-xs file:bg-brand-700 file:text-white cursor-pointer`}
            onChange={(e) => setVideoFile(e.target.files[0])}
          />
        </div>

        {error && (
          <div className="bg-red-950 border border-red-800 text-red-300 text-sm rounded-lg px-4 py-3">
            {error}
          </div>
        )}

        <button
          type="submit"
          disabled={loading}
          className="w-full py-3 bg-brand-600 hover:bg-brand-700 disabled:bg-slate-700 disabled:text-slate-500 text-white font-semibold rounded-lg transition-colors"
        >
          {loading ? 'Uploading…' : 'Submit Project'}
        </button>
      </form>
    </div>
  )
}
