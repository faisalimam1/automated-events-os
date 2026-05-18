import { Routes, Route, Navigate } from 'react-router-dom'
import { useAuth } from './context/AuthContext'
import Layout from './components/Layout'
import Home from './pages/Home'

// i18n bootstrap (must run before any t() call)
import './i18n'

// Applicant
import ApplicantDashboard from './pages/applicant/Dashboard'
import TeamRegister from './pages/applicant/TeamRegister'
import TeamReview from './pages/applicant/TeamReview'
import ProjectSubmit from './pages/applicant/ProjectSubmit'
import TrackSubmission from './pages/applicant/TrackSubmission'
import Feedback from './pages/applicant/Feedback'

// Auth
import ForgotPassword from './pages/auth/ForgotPassword'
import ResetPassword from './pages/auth/ResetPassword'

// Admin
import AdminDashboard from './pages/admin/Dashboard'
import AdminTeams from './pages/admin/Teams'
import AdminTimeline from './pages/admin/Timeline'
import AdminSubmissions from './pages/admin/Submissions'
import EvaluationView from './pages/admin/EvaluationView'
import SimilarityView from './pages/admin/SimilarityView'
import AdminSearch from './pages/admin/Search'

// Judge
import JudgeMobile from './pages/judge/Mobile'

// Mentor
import MentorProfile from './pages/mentor/Profile'

// Public
import Leaderboard from './pages/Leaderboard'

function RequireAuth({ children }) {
  const { user, loading } = useAuth()
  if (loading) return null
  return user ? children : <Navigate to="/" replace />
}

function RequireAdmin({ children }) {
  const { user, loading, isAdmin } = useAuth()
  if (loading) return null
  if (!user) return <Navigate to="/" replace />
  if (!isAdmin) return <Navigate to="/dashboard" replace />
  return children
}

function RequireRole({ roles, children }) {
  const { user, loading } = useAuth()
  if (loading) return null
  if (!user) return <Navigate to="/" replace />
  return roles.includes(user.role) ? children : <Navigate to="/dashboard" replace />
}

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<Home />} />

        {/* Auth */}
        <Route path="/forgot-password" element={<ForgotPassword />} />
        <Route path="/reset-password" element={<ResetPassword />} />

        {/* Applicant */}
        <Route path="/dashboard" element={<RequireAuth><ApplicantDashboard /></RequireAuth>} />
        <Route path="/team/register" element={<RequireAuth><TeamRegister /></RequireAuth>} />
        <Route path="/team/review" element={<RequireAuth><TeamReview /></RequireAuth>} />
        <Route path="/submit" element={<RequireAuth><ProjectSubmit /></RequireAuth>} />
        <Route path="/track/:id" element={<RequireAuth><TrackSubmission /></RequireAuth>} />
        <Route path="/applicant/feedback/:id" element={<RequireAuth><Feedback /></RequireAuth>} />

        {/* Admin */}
        <Route path="/admin" element={<RequireAdmin><AdminDashboard /></RequireAdmin>} />
        <Route path="/admin/teams" element={<RequireAdmin><AdminTeams /></RequireAdmin>} />
        <Route path="/admin/timeline" element={<RequireAdmin><AdminTimeline /></RequireAdmin>} />
        <Route path="/admin/submissions" element={<RequireAdmin><AdminSubmissions /></RequireAdmin>} />
        <Route path="/admin/evaluation/:id" element={<RequireAdmin><EvaluationView /></RequireAdmin>} />
        <Route path="/admin/similarity/:event" element={<RequireAdmin><SimilarityView /></RequireAdmin>} />
        <Route path="/admin/search" element={<RequireAdmin><AdminSearch /></RequireAdmin>} />

        {/* Judge */}
        <Route
          path="/judge"
          element={<RequireRole roles={['judge', 'admin']}><JudgeMobile /></RequireRole>}
        />

        {/* Mentor */}
        <Route
          path="/mentor/profile"
          element={<RequireRole roles={['mentor', 'admin']}><MentorProfile /></RequireRole>}
        />

        {/* Public leaderboard */}
        <Route path="/leaderboard/:event" element={<Leaderboard />} />

        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  )
}
