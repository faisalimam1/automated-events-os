import { useEffect, useState } from 'react'
import { listEvents, updateTimeline, activateEvent, createEvent, getActiveEvent } from '../../api/client'

const STAGES = [
  { key: 'registration_open', label: 'Registration Opens' },
  { key: 'registration_close', label: 'Registration Closes' },
  { key: 'submission_open', label: 'Submission Opens' },
  { key: 'submission_close', label: 'Submission Closes' },
  { key: 'results_date', label: 'Results Date' },
]

export default function AdminTimeline() {
  const [events, setEvents] = useState([])
  const [selected, setSelected] = useState(null)
  const [timeline, setTimeline] = useState({})
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [saved, setSaved] = useState(false)
  const [newEvent, setNewEvent] = useState({ name: '', year: new Date().getFullYear() + 1 })
  const [creating, setCreating] = useState(false)

  const load = async () => {
    const res = await listEvents()
    setEvents(res.data)
    const active = res.data.find(e => e.is_active) || res.data[0]
    if (active) { setSelected(active); setTimeline(active.timeline || {}) }
    setLoading(false)
  }

  useEffect(() => { load() }, [])

  const selectEvent = (e) => { setSelected(e); setTimeline(e.timeline || {}); setSaved(false) }

  const handleSave = async () => {
    setSaving(true)
    try {
      await updateTimeline(selected.id, timeline)
      setSaved(true)
      setTimeout(() => setSaved(false), 3000)
      await load()
    } finally { setSaving(false) }
  }

  const handleActivate = async (id) => {
    await activateEvent(id)
    await load()
  }

  const handleCreate = async () => {
    setCreating(true)
    try {
      await createEvent({ name: newEvent.name || `Girl Geeks ${newEvent.year}`, year: Number(newEvent.year) })
      setNewEvent({ name: '', year: new Date().getFullYear() + 1 })
      await load()
    } finally { setCreating(false) }
  }

  const toInputVal = (iso) => iso ? iso.slice(0, 16) : ''
  const toISO = (val) => val ? new Date(val).toISOString() : undefined

  if (loading) return <div className="text-slate-500 text-sm">Loading…</div>

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <h1 className="text-2xl font-bold text-white">Event Timeline</h1>

      {/* Event selector */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-3">
        <h2 className="text-sm font-semibold text-white">Events</h2>
        <div className="space-y-2">
          {events.map(e => (
            <div key={e.id}
              className={`flex items-center justify-between px-4 py-2.5 rounded-lg cursor-pointer border transition-colors
                ${selected?.id === e.id ? 'border-brand-600 bg-brand-950' : 'border-slate-800 hover:border-slate-600'}`}
              onClick={() => selectEvent(e)}
            >
              <div>
                <span className="text-white text-sm font-medium">{e.name}</span>
                {e.is_active && <span className="ml-2 text-xs text-green-400 bg-green-950 px-2 py-0.5 rounded-full">Active</span>}
              </div>
              {!e.is_active && (
                <button onClick={(ev) => { ev.stopPropagation(); handleActivate(e.id) }}
                  className="text-xs text-slate-400 hover:text-brand-400 transition-colors">
                  Set Active
                </button>
              )}
            </div>
          ))}
        </div>

        {/* Create new event */}
        <div className="flex gap-2 pt-2 border-t border-slate-800">
          <input
            className="flex-1 bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-white text-sm placeholder-slate-500 focus:outline-none focus:border-brand-500"
            placeholder="Event name (e.g. Girl Geeks 2027)"
            value={newEvent.name}
            onChange={e => setNewEvent(n => ({ ...n, name: e.target.value }))}
          />
          <input type="number" className="w-24 bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-brand-500"
            value={newEvent.year} onChange={e => setNewEvent(n => ({ ...n, year: e.target.value }))} />
          <button onClick={handleCreate} disabled={creating}
            className="px-4 py-2 bg-brand-700 hover:bg-brand-600 text-white text-sm rounded-lg transition-colors disabled:opacity-50">
            {creating ? '…' : 'Create'}
          </button>
        </div>
      </div>

      {/* Timeline editor */}
      {selected && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
          <h2 className="text-sm font-semibold text-white">Deadlines — {selected.name}</h2>
          {STAGES.map(({ key, label }) => (
            <div key={key}>
              <label className="block text-xs text-slate-400 mb-1">{label}</label>
              <input
                type="datetime-local"
                className="w-full bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-brand-500"
                value={toInputVal(timeline[key])}
                onChange={e => setTimeline(t => ({ ...t, [key]: toISO(e.target.value) }))}
              />
            </div>
          ))}

          {saved && <div className="text-green-400 text-xs">Saved successfully.</div>}

          <button onClick={handleSave} disabled={saving}
            className="w-full py-2.5 bg-brand-600 hover:bg-brand-700 disabled:bg-slate-700 text-white font-medium text-sm rounded-lg transition-colors">
            {saving ? 'Saving…' : 'Save Timeline'}
          </button>
        </div>
      )}
    </div>
  )
}
