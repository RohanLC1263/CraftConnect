import { BrowserRouter, Routes, Route, Navigate, Outlet } from "react-router-dom"
import { AppLayout } from "@/components/layout/AppLayout"
import DashboardPage from "@/pages/DashboardPage"
import NewMissionPage from "@/pages/NewMissionPage"
import ReportPage from "@/pages/ReportPage"
import StudioPage from "@/pages/StudioPage"
import { PrivateCollection } from "@/components/private-collection"
import { SellingYourWork } from "@/components/selling-your-work"
import "@/i18n"

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppLayout><Outlet /></AppLayout>}>
          {/* Redirect root to Studio */}
          <Route path="/" element={<Navigate to="/studio" replace />} />

          {/* Main "Museum" Routes */}
          <Route path="/studio" element={<DashboardPage />} />
          <Route path="/studio/:mission_id" element={<StudioPage />} />
          <Route path="/collection" element={<PrivateCollection entries={[]} />} />
          <Route path="/selling-your-work" element={<SellingYourWork catalogEntries={[]} />} />

          {/* Detached/Detail Routes */}
          <Route path="/mission/new" element={<NewMissionPage />} />
          <Route path="/mission/:id" element={<Navigate to="/studio/:id" replace />} />
          <Route path="/report/:id" element={<ReportPage />} />

          {/* Legacy Redirects */}
          <Route path="/dashboard" element={<Navigate to="/studio" replace />} />
          <Route path="/new-analysis" element={<Navigate to="/mission/new" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}
