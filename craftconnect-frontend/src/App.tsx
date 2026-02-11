import { BrowserRouter, Routes, Route, Navigate, Outlet, useParams } from "react-router-dom"
import { AppLayout } from "@/components/layout/AppLayout"
import { AuthProvider } from "@/contexts/AuthContext"
import { ProtectedRoute } from "@/components/ProtectedRoute"
import LandingPage from "@/pages/LandingPage"
import LoginPage from "@/pages/LoginPage"
import SignupPage from "@/pages/SignupPage"
import DashboardPage from "@/pages/DashboardPage"
import NewMissionPage from "@/pages/NewMissionPage"
import ReportPage from "@/pages/ReportPage"
import CollectionPage from "@/pages/CollectionPage"
import AdminPage from "@/pages/AdminPage"
import { SellingYourWork } from "@/components/selling-your-work"

// New 4-page Studio imports
import StudioLayout from "@/pages/studio/StudioLayout"
import VisualAnalysisPage from "@/pages/studio/VisualAnalysisPage"
import DraftListingPage from "@/pages/studio/DraftListingPage"
import ReviewSealPage from "@/pages/studio/ReviewSealPage"
import ConversationPage from "@/pages/studio/ConversationPage"
import InterviewPage from "@/pages/studio/InterviewPage"

import "@/i18n"

// Helper component for dynamic redirect
function MissionRedirect() {
  const { id } = useParams()
  return <Navigate to={id ? `/studio/${id}` : "/studio"} replace />
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          {/* Landing Page - No layout wrapper */}
          <Route path="/" element={<LandingPage />} />

          {/* Auth Pages - No layout wrapper */}
          <Route path="/login" element={<LoginPage />} />
          <Route path="/signup" element={<SignupPage />} />

          {/* Protected Routes - Require authentication (P0-3) */}
          <Route element={
            <ProtectedRoute>
              <AppLayout><Outlet /></AppLayout>
            </ProtectedRoute>
          }>
            {/* Studio Dashboard (Start page) */}
            <Route path="/studio" element={<DashboardPage />} />
            <Route path="/admin" element={<AdminPage />} />

            {/* NEW: 4-Page Studio Experience */}
            <Route path="/studio/:missionId" element={<StudioLayout />}>
              <Route index element={<Navigate to="analysis" replace />} />
              <Route path="analysis" element={<VisualAnalysisPage />} />
              <Route path="interview" element={<InterviewPage />} />
              <Route path="draft" element={<DraftListingPage />} />
              <Route path="review" element={<ReviewSealPage />} />
              <Route path="conversation" element={<ConversationPage />} />
            </Route>

            {/* Collection */}
            <Route path="/collection" element={<CollectionPage />} />
            <Route path="/selling-your-work" element={<SellingYourWork catalogEntries={[]} />} />

            {/* Detached/Detail Routes */}
            <Route path="/mission/new" element={<NewMissionPage />} />
            <Route path="/mission/:id" element={<MissionRedirect />} />
            <Route path="/report/:id" element={<ReportPage />} />

            {/* Legacy Redirects */}
            <Route path="/dashboard" element={<Navigate to="/studio" replace />} />
            <Route path="/new-analysis" element={<Navigate to="/mission/new" replace />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}
