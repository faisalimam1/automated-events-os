import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { getMyTeam, registerTeam } from '../../api/client'

const BRANCHES = ['CSE', 'ISE', 'ECE', 'EEE', 'ME', 'CV', 'CH', 'BT', 'Other']
const GENDERS = ['Female', 'Male', 'Other']
const SEMESTERS = [1, 2, 3, 4, 5, 6, 7, 8]

const emptyMember = () => ({ name: '', email: '', phone: '', usn: '', branch: 'CSE', semester: 1, gender: 'Female' })

export default function TeamRegister() {
  const navigate = useNavigate()
  const [teamName, setTeamName] = useState('')
  const [members, setMembers] = useState([emptyMember()])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [existingTeam, setExistingTeam] = useState(null)

  useEffect(() => {
    getMyTeam().then(r => {
      if (r.data) {
        setExistingTeam(r.data)
        if (r.data.locked_at) navigate('/team/review')
        else {
          setTeamName(r.data.team_name)
          if (r.data.members?.length) setMembers(r.data.members.map(m => ({ ...m })))
        }
      }
    }).catch(() => {})
  }, [])

  const updateMember = (i, field, value) => {
    const next = [...members]
    next[i] = { ...next[i], [field]: value }
    setMembers(next)
  }

  const addMember = () => {
    if (members.length >= 5) return
    setMembers([...members, emptyMember()])
  }

  const removeMember = (i) => {
    if (members.length <= 1) return
    setMembers(members.filter((_, idx) => idx !== i))
  }

  // Live gender validation feedback
  const femaleCount = members.filter(m => m.gender === 'Female').length
  const maleCount = members.filter(m => m.gender === 'Male').length
  const requiredFemale = Math.ceil(members.length / 2)
  const genderOk = femaleCount >= requiredFemale && maleCount >= 1

  const handleSave = async (goToReview = false) => {
    setError(null)
    setLoading(true)
    try {
      const res = await registerTeam({ team_name: teamName, members })
      if (goToReview) navigate('/team/review', { state: { team: res.data } })
    } catch (err) {
      setError(err.response?.data?.detail ?? 'Failed to save team.')
    } finally {
      setLoading(false)
    }
  }

  const inputCls = 'w-full bg-slate-800 border border-slate-700 rounded px-3 py-2 text-white text-sm placeholder-slate-500 focus:outline-none focus:border-brand-500'
  const selectCls = `${inputCls} cursor-pointer`

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Register Your Team</h1>
        <p className="text-slate-400 text-sm mt-1">
          Max 5 members · Min 50% female · Min 1 male · Review before final submit
        </p>
      </div>

      {/* Team name */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-3">
        <label className="block text-sm font-medium text-slate-300">Team Name</label>
        <input
          className={inputCls}
          placeholder="e.g. Team Nova"
          value={teamName}
          onChange={e => setTeamName(e.target.value)}
        />
      </div>

      {/* Members */}
      <div className="space-y-4">
        {members.map((m, i) => (
          <div key={i} className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-sm font-medium text-white">
                Member {i + 1} {i === 0 && <span className="text-brand-400 text-xs">(Team Lead)</span>}
              </span>
              {i > 0 && (
                <button onClick={() => removeMember(i)} className="text-xs text-slate-600 hover:text-red-400 transition-colors">
                  Remove
                </button>
              )}
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs text-slate-500 mb-1">Full Name</label>
                <input className={inputCls} placeholder="Full name" value={m.name} onChange={e => updateMember(i, 'name', e.target.value)} />
              </div>
              <div>
                <label className="block text-xs text-slate-500 mb-1">Email</label>
                <input type="email" className={inputCls} placeholder="email@example.com" value={m.email} onChange={e => updateMember(i, 'email', e.target.value)} />
              </div>
              <div>
                <label className="block text-xs text-slate-500 mb-1">Phone</label>
                <input className={inputCls} placeholder="+91 9876543210" value={m.phone} onChange={e => updateMember(i, 'phone', e.target.value)} />
              </div>
              <div>
                <label className="block text-xs text-slate-500 mb-1">College Roll / USN</label>
                <input className={inputCls} placeholder="1XX22XX000" value={m.usn} onChange={e => updateMember(i, 'usn', e.target.value)} />
              </div>
              <div>
                <label className="block text-xs text-slate-500 mb-1">Branch</label>
                <select className={selectCls} value={m.branch} onChange={e => updateMember(i, 'branch', e.target.value)}>
                  {BRANCHES.map(b => <option key={b}>{b}</option>)}
                </select>
              </div>
              <div>
                <label className="block text-xs text-slate-500 mb-1">Semester</label>
                <select className={selectCls} value={m.semester} onChange={e => updateMember(i, 'semester', Number(e.target.value))}>
                  {SEMESTERS.map(s => <option key={s} value={s}>{s}</option>)}
                </select>
              </div>
              <div>
                <label className="block text-xs text-slate-500 mb-1">Gender</label>
                <select className={selectCls} value={m.gender} onChange={e => updateMember(i, 'gender', e.target.value)}>
                  {GENDERS.map(g => <option key={g}>{g}</option>)}
                </select>
              </div>
            </div>
          </div>
        ))}

        {members.length < 5 && (
          <button
            onClick={addMember}
            className="w-full py-2.5 border border-dashed border-slate-700 hover:border-brand-600 text-slate-500 hover:text-brand-400 text-sm rounded-xl transition-colors"
          >
            + Add Member ({members.length}/5)
          </button>
        )}
      </div>

      {/* Gender validation indicator */}
      <div className={`text-xs px-4 py-2.5 rounded-lg border ${genderOk ? 'bg-green-950 border-green-800 text-green-400' : 'bg-red-950 border-red-800 text-red-400'}`}>
        {genderOk
          ? `✓ Gender requirements met (${femaleCount} female, ${maleCount} male)`
          : `✗ Need ${requiredFemale} female member(s) and at least 1 male — currently ${femaleCount}F, ${maleCount}M`}
      </div>

      {error && <div className="bg-red-950 border border-red-800 text-red-300 text-sm rounded-lg px-4 py-3">{error}</div>}

      <div className="flex gap-3">
        <button
          onClick={() => handleSave(false)}
          disabled={loading}
          className="px-5 py-2.5 border border-slate-700 hover:border-slate-500 text-slate-300 text-sm rounded-lg transition-colors disabled:opacity-50"
        >
          Save Draft
        </button>
        <button
          onClick={() => handleSave(true)}
          disabled={loading || !teamName || !genderOk}
          className="flex-1 py-2.5 bg-brand-600 hover:bg-brand-700 disabled:bg-slate-700 disabled:text-slate-500 text-white font-semibold text-sm rounded-lg transition-colors"
        >
          {loading ? 'Saving…' : 'Review & Submit →'}
        </button>
      </div>
    </div>
  )
}
