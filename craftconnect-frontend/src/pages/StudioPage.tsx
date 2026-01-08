import { useEffect, useState } from "react"
import { useParams, useNavigate } from "react-router-dom"
import { EmptyEasel } from "@/components/chapters/empty-easel"
import { VisualInspection } from "@/components/chapters/visual-inspection"
import { MakersMark } from "@/components/chapters/makers-mark"
import { WorkingDraft } from "@/components/chapters/working-draft"
import { CuratorsSeal } from "@/components/chapters/curators-seal"

// Type imports matching backend schemas
import type { ImageQualityData } from "@/types/visual-inspection"
import type { ArtisanTrustData } from "@/types/makers-mark"
import type { ListingDraftData } from "@/types/working-draft"
import type { ReadinessData } from "@/types/curators-seal"

interface StudioData {
    imageUrl?: string
    qualityReport?: ImageQualityData
    trustProfile?: ArtisanTrustData
    listingDraft?: ListingDraftData
    readinessReport?: ReadinessData
}


export default function StudioPage() {
    const { mission_id } = useParams<{ mission_id: string }>()
    const navigate = useNavigate()
    const [missionStatus, setMissionStatus] = useState<string | null>(null)
    const [data, setData] = useState<StudioData>({})
    const [loading, setLoading] = useState(true)



    // Initial Fetch
    useEffect(() => {
        if (!mission_id) return
        fetchStudioData(mission_id)
    }, [mission_id])

    const fetchStudioData = async (id: string) => {
        const newData: StudioData = {}

        // Fetch Status (for locking/sealing state)
        try {
            const statusRes = await fetch(`/api/mission/${id}/status`)
            if (statusRes.ok) {
                const statusData = await statusRes.json()
                setMissionStatus(statusData.global_status)
            }
        } catch (err) {
            console.warn("Status fetch failed")
        }

        // Fetch image URL & Manifest
        try {
            const manifestRes = await fetch(`/api/mission/${id}/report`)
            if (manifestRes.ok) {
                const manifest = await manifestRes.json()
                newData.imageUrl = manifest.image

                // If the manifest has catalog info (optional, depends on backend schema), use it
                // But mostly we rely on readiness report or status endpoint
            }
        } catch (err) {
            console.warn("Image manifest not available yet")
        }

        // Chapter 2: Visual Inspection
        try {
            const qualityRes = await fetch(`/data/missions/${id}/vision/quality_report.json`)
            if (qualityRes.ok) newData.qualityReport = await qualityRes.json()
        } catch (err) { }

        // Chapter 3: Maker's Mark
        try {
            const trustRes = await fetch(`/data/missions/${id}/artisan/profile.json`)
            if (trustRes.ok) newData.trustProfile = await trustRes.json()
        } catch (err) { }

        // Chapter 4: Working Draft
        try {
            const draftRes = await fetch(`/data/missions/${id}/listing/draft.json`)
            if (draftRes.ok) newData.listingDraft = await draftRes.json()
        } catch (err) { }

        // Chapter 5: Curator's Seal
        try {
            const readinessRes = await fetch(`/data/missions/${id}/readiness/report.json`)
            if (readinessRes.ok) newData.readinessReport = await readinessRes.json()
        } catch (err) { }

        setData(newData)
        setLoading(false)
    }

    // --- WRITE ACTIONS ---

    const isSealed = missionStatus === 'CURATED_CATALOG'

    const handleSaveMakerProfile = async (sectionId: string, value: string) => {
        if (isSealed || !data.trustProfile) return

        try {
            // Client-side: Update local state 
            const updatedSections = data.trustProfile.profile_sections.map((s: any) =>
                s.id === sectionId ? { ...s, content: value } : s
            )

            // Optimistic update locally
            const newProfile = { ...data.trustProfile, profile_sections: updatedSections }
            setData(prev => ({ ...prev, trustProfile: newProfile }))

            // Send to backend
            // Note: This sends the WHOLE sections array. 
            // If backend does `current_data.update(payload)`, it replaces `profile_sections`.
            await fetch(`/api/mission/${mission_id}/artisan/profile`, {
                method: 'PATCH',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    profile: { profile_sections: updatedSections }
                })
            })

        } catch (err) {
            console.error("Failed to save profile", err)
            // Rollback?
            fetchStudioData(mission_id!) // Reload on error
        }
    }

    const handleSaveListingDraft = async (fieldId: string, value: string) => {
        if (isSealed || !data.listingDraft) return

        // Draft fields are top-level or nested? 
        // draft.json has `title`, `description`, etc. which are objects `{ content: "...", ... }`
        // or just strings? 
        // `ListingDraft` type has `title: ListingField`.
        // `ListingField` has `content: string`.
        // So I need to update `draft.title.content`.
        // Backend: `current_data[key] = value`.

        const draft = data.listingDraft
        let newDraft = { ...draft }

        // Helper to find and update field
        // draftData has title, description, materials...
        // AND bullet_points array.

        const topFields = ['title', 'description', 'materials', 'care_instructions', 'artisan_attribution'] as const
        let found = false

        for (const key of topFields) {
            if (draft[key]?.id === fieldId) {
                newDraft[key] = { ...draft[key], content: value }
                found = true
                break
            }
        }

        if (!found) {
            // Check bullet points
            newDraft.bullet_points = draft.bullet_points.map((bp: any) =>
                bp.id === fieldId ? { ...bp, content: value } : bp
            )
        }

        // Optimistic
        setData(prev => ({ ...prev, listingDraft: newDraft }))

        // Send to backend
        // We send the whole root keys that changed?
        // Backend merges top-level keys.
        // So `draft: { title: { ... } }` replaces `title`.
        // This works.

        await fetch(`/api/mission/${mission_id}/listing/draft`, {
            method: 'PATCH',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                draft: newDraft
            })
        })
    }

    const handleSealMission = async () => {
        try {
            const res = await fetch(`/api/mission/${mission_id}/seal`, { method: 'POST' })
            if (res.ok) {
                await res.json() // Consume response
                // Update local state to sealed
                setMissionStatus('CURATED_CATALOG')
                // Force reload to ensure consistency
                fetchStudioData(mission_id!)
            }
        } catch (err) {
            console.error("Failed to seal", err)
        }
    }

    const handleCreateVersion = async () => {
        try {
            const res = await fetch(`/api/mission/${mission_id}/version`, { method: 'POST' })
            if (res.ok) {
                const result = await res.json()
                // Redirect
                window.location.href = `/studio/${result.new_mission_id}`
            }
        } catch (err) {
            console.error("Failed to create version", err)
        }
    }

    if (loading) {
        return (
            <div className="min-h-screen bg-canvas flex items-center justify-center">
                <div className="text-center space-y-4">
                    <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-terracotta mx-auto"></div>
                    <p className="text-muted-foreground font-light">Loading documentation...</p>
                </div>
            </div>
        )
    }

    // Handler for re-upload (navigates to start new mission)
    const handleReUpload = () => {
        navigate('/dashboard')
    }

    // Check if any data is missing for status info
    const hasSomeData = data.qualityReport || data.trustProfile || data.listingDraft || data.readinessReport
    const allDataLoaded = data.qualityReport && data.trustProfile && data.listingDraft && data.readinessReport

    return (
        <div className="studio-scroll bg-canvas">
            {/* Status Banner for In-Progress Missions */}
            {missionStatus === 'IN_PROGRESS' && (
                <div className="fixed top-0 left-0 right-0 bg-amber-50 border-b border-amber-200 px-4 py-2 z-20">
                    <p className="text-sm text-amber-800 text-center">
                        <span className="animate-pulse">⏳</span> Analysis in progress... Sections will appear as they complete.
                    </p>
                </div>
            )}

            {/* Status Banner for Failed/Partial Missions */}
            {missionStatus === 'FAILED' && (
                <div className="fixed top-0 left-0 right-0 bg-red-50 border-b border-red-200 px-4 py-2 z-20">
                    <p className="text-sm text-red-800 text-center">
                        ⚠️ Some analysis steps encountered issues. Available sections shown below.
                    </p>
                </div>
            )}

            {/* Chapter 1: Always visible - Upload ceremony (with working re-upload) */}
            <EmptyEasel
                onImageUpload={handleReUpload}
            />

            {/* Chapter 2: Visual Inspection */}
            {data.qualityReport && data.imageUrl && (
                <VisualInspection
                    qualityData={data.qualityReport}
                    imageUrl={data.imageUrl}
                />
            )}

            {/* Chapter 3: Maker's Mark */}
            {data.trustProfile && (
                <MakersMark
                    trustData={data.trustProfile}
                    onInputChange={handleSaveMakerProfile}
                />
            )}

            {/* Chapter 4: Working Draft */}
            {data.listingDraft && data.imageUrl && (
                <WorkingDraft
                    draftData={data.listingDraft}
                    imageUrl={data.imageUrl}
                    onFieldEdit={handleSaveListingDraft}
                />
            )}

            {/* Chapter 5: Curator's Seal */}
            {data.readinessReport && (
                <CuratorsSeal
                    readinessData={data.readinessReport}
                    onSeal={handleSealMission}
                    onCreateVersion={handleCreateVersion}
                    isSealed={isSealed}
                />
            )}

            {/* Calm inline message if chapters are pending */}
            {!hasSomeData && (
                <div className="max-w-3xl mx-auto py-20 text-center">
                    <p className="text-sm text-muted-foreground font-light italic">
                        Documentation sections will appear here as they become ready.
                    </p>
                </div>
            )}

            {/* Partial data message */}
            {hasSomeData && !allDataLoaded && missionStatus !== 'IN_PROGRESS' && (
                <div className="max-w-3xl mx-auto py-12 text-center border-t border-stone-200">
                    <p className="text-xs text-muted-foreground/60 uppercase tracking-wider mb-2">
                        Remaining Sections
                    </p>
                    <p className="text-sm text-muted-foreground font-light">
                        {!data.qualityReport && "Visual Inspection • "}
                        {!data.trustProfile && "Maker's Mark • "}
                        {!data.listingDraft && "Working Draft • "}
                        {!data.readinessReport && "Curator's Seal"}
                    </p>
                </div>
            )}
        </div>
    )
}

