import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider, useAuth } from './contexts/AuthContext'
import ProtectedRoute from './components/ProtectedRoute'
import Layout from './components/Layout'
import LoginPage from './pages/LoginPage'
import HomePage from './pages/HomePage'
import OverviewPage from './pages/OverviewPage'
import TodayPage from './pages/TodayPage'
import OrganizationsPage from './pages/OrganizationsPage'
import OrganizationDetailPage from './pages/OrganizationDetailPage'
import FollowUpsPage from './pages/FollowUpsPage'
import SchedulingPage from './pages/SchedulingPage'
import EnrollmentsPage from './pages/EnrollmentsPage'
import IssuesPage from './pages/IssuesPage'
import ClientListPage from './pages/ClientListPage'
import ClientProfilePage from './pages/ClientProfilePage'
import AddClientPage from './pages/AddClientPage'
import SettingsPage from './pages/SettingsPage'
import LeadsPage from './pages/LeadsPage'
import SupportPage from './pages/SupportPage'
import ActivityPage from './pages/ActivityPage'
import AnalyticsPage from './pages/AnalyticsPage'
import ClaimsAppealPage from './pages/ClaimsAppealPage'
import ComparisonHistoryPage from './pages/ComparisonHistoryPage'
import PlanComparisonPage from './pages/PlanComparisonPage'
import NetworkVerificationPage from './pages/NetworkVerificationPage'
import CoverageTranslatorPage from './pages/CoverageTranslatorPage'
import TemporalPlanPage from './pages/TemporalPlanPage'
import CostCalculatorPage from './pages/CostCalculatorPage'
import OnboardingSuccessPage from './pages/OnboardingSuccessPage'
import FeedbackDashboardPage from './pages/FeedbackDashboardPage'
import AdminPage from './pages/AdminPage'
import AdminRoute from './components/AdminRoute'
import DocumentArchivePage from './pages/DocumentArchivePage'
import DocumentsPage from './pages/DocumentsPage'
import ComingSoonPage from './pages/ComingSoonPage'
import FreeTextAgentGate from './components/FreeTextAgentGate'
import { EnvironmentProvider } from './contexts/EnvironmentContext'

// At `/`, show the public marketing page to logged-out visitors; redirect
// authenticated users into their workspace so they don't see a sales pitch
// every time they hit the root URL.
function HomeGate() {
  const { isAuthenticated } = useAuth()
  return isAuthenticated ? <Navigate to="/today" replace /> : <HomePage />
}

export default function App() {
  return (
    <BrowserRouter>
      <EnvironmentProvider>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/" element={<HomeGate />} />
          <Route
            element={
              <ProtectedRoute>
                <Layout />
              </ProtectedRoute>
            }
          >
            <Route path="today" element={<TodayPage />} />
            <Route path="overview" element={<OverviewPage />} />
            <Route path="dashboard" element={<Navigate to="/overview" replace />} />
            <Route path="organizations" element={<OrganizationsPage />} />
            <Route path="organizations/:id" element={<OrganizationDetailPage />} />
            <Route path="follow-ups" element={<FollowUpsPage />} />
            <Route path="scheduling" element={<SchedulingPage />} />
            <Route path="enrollments" element={<EnrollmentsPage />} />
            <Route path="issues" element={<IssuesPage />} />
            <Route path="clients" element={<ClientListPage />} />
            <Route path="documents" element={<DocumentsPage />} />
            <Route path="documents/archive" element={<DocumentArchivePage />} />
            <Route path="clients/new" element={<AddClientPage />} />
            <Route path="clients/success" element={<OnboardingSuccessPage />} />
            <Route path="clients/:id" element={<ClientProfilePage />} />
            <Route path="compare" element={<PlanComparisonPage />} />
            <Route path="network" element={<NetworkVerificationPage />} />
            <Route path="translator" element={<FreeTextAgentGate title="Explain Coverage" icon="explain"><CoverageTranslatorPage /></FreeTextAgentGate>} />
            <Route path="plan" element={<TemporalPlanPage />} />
            <Route path="calculator" element={<CostCalculatorPage />} />
            <Route path="appeals" element={<FreeTextAgentGate title="Draft Appeal" icon="appeal"><ClaimsAppealPage /></FreeTextAgentGate>} />
            <Route path="history" element={<ComparisonHistoryPage />} />
            <Route path="leads" element={<LeadsPage />} />
            <Route path="feedback" element={<FeedbackDashboardPage />} />
            <Route path="analytics" element={<AnalyticsPage />} />
            <Route path="activity" element={<ActivityPage />} />
            <Route path="approvals" element={<ComingSoonPage group="Daily" title="Approvals" icon="approve" description="Every action that needs your sign-off before it happens." />} />
            <Route path="ask" element={<FreeTextAgentGate title="Ask HealthFlow" icon="ask"><ComingSoonPage group="AI Tools" title="Ask HealthFlow" icon="ask" description="Ask questions about a client's coverage in plain language." /></FreeTextAgentGate>} />
            <Route path="connectors" element={<ComingSoonPage group="Settings" title="Connectors" icon="connect" description="Connect your email, calendar, and carrier portals." />} />
            <Route path="settings" element={<SettingsPage />} />
            <Route path="support" element={<SupportPage />} />
            <Route
              path="admin"
              element={
                <AdminRoute>
                  <AdminPage />
                </AdminRoute>
              }
            />
          </Route>
        </Routes>
      </AuthProvider>
      </EnvironmentProvider>
    </BrowserRouter>
  )
}
