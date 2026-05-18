import axios from 'axios'

const api = axios.create({ baseURL: '/api/v1', timeout: 30000 })

// Attach JWT to every request
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('gg_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// ── Auth ──────────────────────────────────────────────────────────────────────
export const googleLogin = (id_token) => axios.post('/auth/google', { id_token })
export const register = (data) => axios.post('/auth/register', data)
export const passwordLogin = (data) => axios.post('/auth/login', data)
export const getMe = () => api.get('/auth/me')
export const requestPasswordReset = (email) => axios.post('/auth/password/forgot', { email })
export const resetPassword = (token, new_password) =>
  axios.post('/auth/password/reset', { token, new_password })
export const sendVerifyEmail = () => api.post('/auth/email/verify/send')
export const confirmEmail = (token) => axios.post('/auth/email/verify', { token })

// ── Events ────────────────────────────────────────────────────────────────────
export const getActiveEvent = () => api.get('/events/active')
export const listEvents = () => api.get('/events')
export const createEvent = (data) => api.post('/events', data)
export const updateTimeline = (id, timeline) => api.put(`/events/${id}/timeline`, timeline)
export const activateEvent = (id) => api.patch(`/events/${id}/activate`)

// ── Teams (applicant) ─────────────────────────────────────────────────────────
export const getMyTeam = () => api.get('/teams/my')
export const registerTeam = (data) => api.post('/teams', data)
export const submitTeamForReview = (id) => api.post(`/teams/${id}/submit`)

// ── Teams (admin) ─────────────────────────────────────────────────────────────
export const listAllTeams = () => api.get('/admin/teams')
export const listTeamsByEvent = (eventId) => api.get(`/admin/teams/event/${eventId}`)
export const updateTeamStatus = (id, data) => api.patch(`/admin/teams/${id}/status`, data)
export const sendTeamFeedback = (id, feedback) => api.post(`/admin/teams/${id}/feedback`, { feedback })

// ── Submissions ───────────────────────────────────────────────────────────────
export const submitProject = (formData) =>
  api.post('/submit', formData, { headers: { 'Content-Type': 'multipart/form-data' } })
export const listSubmissions = () => api.get('/submissions')
export const getSubmission = (id) => api.get(`/submissions/${id}`)

// ── Pipeline ──────────────────────────────────────────────────────────────────
export const getSubmissionStatus = (id) => api.get(`/pipeline/${id}`)
export const getEventStatus = (name) => api.get(`/pipeline/event/${name}`)
export const runPipeline = (id) => api.post(`/pipeline/run/${id}`)

// ── Evaluations ───────────────────────────────────────────────────────────────
export const getEvaluation = (id) => api.get(`/evaluations/${id}`)
export const overrideScores = (id, data) => api.patch(`/evaluations/${id}`, data)
export const listEvaluations = () => api.get('/evaluations')

// ── Similarity ────────────────────────────────────────────────────────────────
export const runSimilarityCheck = (event) => api.post(`/similarity/check/${event}`)
export const getSimilarityReports = (event) => api.get(`/similarity/${event}`)
export const getFlaggedPairs = (event) => api.get(`/similarity/${event}/flagged`)

// ── Search + RAG (admin/judge) ────────────────────────────────────────────────
export const semanticSearch = (q, opts = {}) =>
  api.get('/search/', { params: { q, ...opts } })
export const crossEventMatches = (id, opts = {}) =>
  api.get(`/search/cross/${id}`, { params: opts })
export const judgePrecedents = (id, top_k = 5) =>
  api.get(`/rag/precedents/${id}`, { params: { top_k } })

// ── Mentors ───────────────────────────────────────────────────────────────────
export const updateMentorProfile = (data) => api.put('/mentors/me/profile', data)
export const matchMentorsForTeam = (teamId, top_k = 3) =>
  api.get(`/mentors/match/${teamId}`, { params: { top_k } })
export const notifyMentorMatches = (teamId, top_k = 3) =>
  api.post(`/mentors/notify/${teamId}`, null, { params: { top_k } })

// ── Leaderboard ───────────────────────────────────────────────────────────────
export const getLeaderboard = (event) => axios.get(`/api/v1/leaderboard/${event}`)
export const freezeLeaderboard = (event) => api.post(`/leaderboard/${event}/freeze`)
export const unfreezeLeaderboard = (event) => api.post(`/leaderboard/${event}/unfreeze`)

// ── Feedback (participant view) ───────────────────────────────────────────────
export const getMyFeedback = (id) => api.get(`/feedback/my/${id}`)
export const emailFeedback = (id) => api.post(`/feedback/send/${id}`)

// ── Inclusive content check ───────────────────────────────────────────────────
export const inclusiveCheck = (text) => api.post('/inclusive-check', { text })

// ── Integrations + audit ──────────────────────────────────────────────────────
export const exportSheets = (event) => api.post(`/integrations/sheets/export/${event}`)
export const chatBroadcast = (message) => api.post('/integrations/chat/broadcast', { message })
export const listAudit = (limit = 200) => api.get('/audit/', { params: { limit } })

// ── Live status (SSE / WebSocket) ─────────────────────────────────────────────
export function openSubmissionStatusSSE(id, onEvent) {
  const url = `/api/v1/live/submission/${id}/sse`
  const es = new EventSource(url)
  es.addEventListener('snapshot', (e) => onEvent('snapshot', JSON.parse(e.data)))
  es.addEventListener('status', (e) => onEvent('status', JSON.parse(e.data)))
  es.addEventListener('ping', () => {})
  es.onerror = () => onEvent('error', null)
  return () => es.close()
}
