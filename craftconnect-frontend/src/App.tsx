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

import StudioLayout from "@/pages/studio/StudioLayout"
import VisualAnalysisPage from "@/pages/studio/VisualAnalysisPage"
import DraftListingPage from "@/pages/studio/DraftListingPage"
import ReviewSealPage from "@/pages/studio/ReviewSealPage"
import ConversationPage from "@/pages/studio/ConversationPage"
import InterviewPage from "@/pages/studio/InterviewPage"

import "@/i18n"

function MissionRedirect() {
  const { id } = useParams()
  return <Navigate to={id ? `/studio/${id}` : "/studio"} replace />
}

function StudioConversationRedirect() {
  const { missionId } = useParams()
  return <Navigate to={missionId ? `/conversation/${missionId}` : "/conversation"} replace />
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/signup" element={<SignupPage />} />

          <Route element={
            <ProtectedRoute>
              <AppLayout><Outlet /></AppLayout>
            </ProtectedRoute>
          }>
            <Route path="/studio" element={<DashboardPage />} />
            <Route path="/admin" element={<AdminPage />} />

            <Route path="/studio/:missionId" element={<StudioLayout />}>
              <Route index element={<Navigate to="analysis" replace />} />
              <Route path="analysis" element={<VisualAnalysisPage />} />
              <Route path="interview" element={<InterviewPage />} />
              <Route path="draft" element={<DraftListingPage />} />
              <Route path="review" element={<ReviewSealPage />} />
              <Route path="conversation" element={<StudioConversationRedirect />} />
            </Route>

            <Route path="/collection" element={<CollectionPage />} />
            <Route path="/conversation" element={<ConversationPage />} />
            <Route path="/conversation/:missionId" element={<ConversationPage />} />
            <Route path="/selling-your-work" element={<SellingYourWork catalogEntries={[]} />} />

            <Route path="/mission/new" element={<NewMissionPage />} />
            <Route path="/mission/:id" element={<MissionRedirect />} />
            <Route path="/report/:id" element={<ReportPage />} />

            <Route path="/dashboard" element={<Navigate to="/studio" replace />} />
            <Route path="/new-analysis" element={<Navigate to="/mission/new" replace />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}
