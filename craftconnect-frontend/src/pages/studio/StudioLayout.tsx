"use client"

import { Outlet, Navigate, useParams, useLocation } from 'react-router-dom';
import { StudioProvider, useStudio } from '@/contexts/StudioContext';
import { StudioNavigation } from '@/components/studio/StudioNavigation';
import { formatCraftClassName } from '@/lib/craft-display';

// ============================================================================
// STUDIO LAYOUT WRAPPER
// Provides shared context and navigation for all Studio sub-pages
// ============================================================================

function DebugOverlay() {
    // Safety check: hooks must be used inside provider. 
    // Since this is rendered INSIDE StudioProvider, it should work.
    const state = useStudio();
    if (!state) return null;

    const { missionId, loading, error, missionReport } = state;

    return (
        <div className="fixed bottom-4 right-4 z-[9999] p-4 bg-black/90 text-white text-xs font-mono rounded shadow-lg max-w-sm overflow-auto max-h-60 opacity-90 border border-white/20 select-text">
            <h4 className="font-bold border-b border-white/20 mb-2 pb-1 text-yellow-400">DEBUG CONTEXT</h4>
            <div className="space-y-1">
                <div className="flex justify-between"><span>MissionID:</span> <span className="font-bold">{missionId}</span></div>
                <div className="flex justify-between"><span>Loading:</span> <span className={loading ? 'text-red-400 font-bold' : 'text-green-400'}>{String(loading)}</span></div>
                <div className="flex justify-between"><span>Error:</span> <span className="text-red-400">{error || 'None'}</span></div>
                <div className="flex justify-between"><span>Report:</span> <span className={missionReport ? 'text-green-400' : 'text-red-400'}>{missionReport ? 'Loaded' : 'Null'}</span></div>
                {missionReport && (
                    <>
                        <div className="flex justify-between"><span>Status:</span> <span className="text-blue-300">{missionReport.status}</span></div>
                        <div className="flex justify-between"><span>Class:</span> <span className="font-bold text-blue-300">{formatCraftClassName(missionReport.predicted_class)}</span></div>
                    </>
                )}
            </div>
        </div>
    );
}

export default function StudioLayout() {
    const { missionId } = useParams<{ missionId: string }>();
    const location = useLocation();

    const showDebugOverlay = import.meta.env.DEV && import.meta.env.VITE_DEBUG_OVERLAY === 'true';

    // Redirect /studio/:missionId to /studio/:missionId/analysis
    if (location.pathname === `/studio/${missionId}`) {
        return <Navigate to={`/studio/${missionId}/analysis`} replace />;
    }

    if (!missionId) {
        return <Navigate to="/studio" replace />;
    }

    return (
        <StudioProvider>
            <div className="min-h-screen bg-canvas">
                {/* Persistent Navigation */}
                <StudioNavigation />

                {/* Page Content - Add padding-top to account for fixed navigation */}
                <main className="pb-20 p-8 md:p-12 pt-72">
                    <Outlet />
                    {showDebugOverlay && <DebugOverlay />}
                </main>
            </div>
        </StudioProvider>
    );
}
