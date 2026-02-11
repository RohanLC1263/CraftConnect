import { useEffect, useState } from "react"
import { useParams, useNavigate } from "react-router-dom"
import { useTranslation } from "react-i18next"
import { EmptyEasel } from "@/components/chapters/empty-easel"
import { VisualInspection } from "@/components/chapters/visual-inspection"
import { MakersMark } from "@/components/chapters/makers-mark"
import { WorkingDraft } from "@/components/chapters/working-draft"
import { CuratorsSeal } from "@/components/chapters/curators-seal"
import { StudioTableOfContents } from "@/components/studio-toc"

import { apiFetch, toAssetUrl } from "@/lib/api"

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
    const { t } = useTranslation()
    const [missionStatus, setMissionStatus] = useState<string | null>(null)
    const [data, setData] = useState<StudioData>({})
    const [activeSection, setActiveSection] = useState("project-source")
    const [loading, setLoading] = useState(true)
    const [loadError, setLoadError] = useState<string | null>(null)



    // Initial Fetch
    useEffect(() => {
        if (!mission_id) return
        fetchStudioData(mission_id)
    }, [mission_id])

    const fetchStudioData = async (id: string) => {
        const newData: StudioData = {}
        setLoadError(null)
        setLoading(true)

        // Fetch Status (for locking/sealing state)
        try {
            const statusRes = await apiFetch(`/api/mission/${id}/status`)
            if (statusRes.ok) {
                const statusData = await statusRes.json()
                setMissionStatus(statusData.global_status)
            }
        } catch (err) {
            console.warn("Status fetch failed")
        }

        // Fetch image URL & Manifest
        try {
            const manifestRes = await apiFetch(`/api/mission/${id}/report`)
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
            const qualityRes = await apiFetch(`/data/missions/${id}/vision/quality_report.json`)
            if (qualityRes.ok) newData.qualityReport = await qualityRes.json()
        } catch (err) { }

        // Chapter 3: Maker's Mark
        try {
            const trustRes = await apiFetch(`/data/missions/${id}/artisan/profile.json`)
            if (trustRes.ok) newData.trustProfile = await trustRes.json()
        } catch (err) { }

        // Chapter 4: Working Draft
        try {
            const draftRes = await apiFetch(`/data/missions/${id}/listing/draft.json`)
            if (draftRes.ok) newData.listingDraft = await draftRes.json()
        } catch (err) { }

        // Chapter 5: Curator's Seal
        try {
            const readinessRes = await apiFetch(`/data/missions/${id}/readiness/report.json`)
            if (readinessRes.ok) newData.readinessReport = await readinessRes.json()
        } catch (err) { }

        setData(newData)
        setLoading(false)

        if (!newData.imageUrl && !newData.qualityReport && !newData.trustProfile && !newData.listingDraft && !newData.readinessReport) {
            setLoadError(t("studio.page.error_not_available"))
        }
    }

    // Scroll Spy for Active Section
    useEffect(() => {
        const handleScroll = () => {
            const sections = [
                "project-source",
                "visual-inspection",
                "makers-mark",
                "working-draft",
                "curators-seal"
            ]

            for (const section of sections) {
                const element = document.getElementById(section)
                if (element) {
                    const rect = element.getBoundingClientRect()
                    if (rect.top >= 0 && rect.top <= 300) {
                        setActiveSection(section)
                        break
                    }
                }
            }
        }
        window.addEventListener("scroll", handleScroll)
        return () => window.removeEventListener("scroll", handleScroll)
    }, [])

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
            await apiFetch(`/api/mission/${mission_id}/artisan/profile`, {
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

        await apiFetch(`/api/mission/${mission_id}/listing/draft`, {
            method: 'PATCH',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                draft: newDraft
            })
        })
    }

    const handleSealMission = async () => {
        try {
            const res = await apiFetch(`/api/mission/${mission_id}/seal`, { method: 'POST' })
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
            const res = await apiFetch(`/api/mission/${mission_id}/version`, { method: 'POST' })
            if (res.ok) {
                const result = await res.json()
                // Redirect
                navigate(`/studio/${result.new_mission_id}`)
            }
        } catch (err) {
            console.error("Failed to create version", err)
        }
    }



    // Handler for re-upload (navigates to start new mission)
    const handleReUpload = () => {
        navigate('/dashboard')
    }

    // Check if any data is missing for status info
    const hasSomeData = data.qualityReport || data.trustProfile || data.listingDraft || data.readinessReport
    const allDataLoaded = data.qualityReport && data.trustProfile && data.listingDraft && data.readinessReport

    return (
        <div className="studio-scroll bg-canvas xl:pr-72">
            {/* Status Banner for In-Progress Missions */}
            {/* Status Banner for Failed/Partial Missions */}
            {missionStatus === 'FAILED' && (
                <div className="fixed top-0 left-0 right-0 bg-red-50 border-b border-red-200 px-4 py-2 z-20">
                    <p className="text-sm text-red-800 text-center">
                        {t("studio.page.status_encounter_issues")}
                    </p>
                </div>
            )}

            {/* Navigation TOC */}
            <StudioTableOfContents missionStatus={missionStatus} activeSection={activeSection} />

            {loadError && (
                <div className="max-w-3xl mx-auto pt-24 pb-6 text-center">
                    <p className="text-sm text-amber-700 bg-amber-50 border border-amber-200 rounded-lg px-4 py-3">
                        {loadError}
                    </p>
                </div>
            )}

            {/* Chapter 1: Always visible - Upload ceremony or Project Source */}
            <div id="project-source" className="min-h-screen snap-start pt-20">
                <EmptyEasel
                    onImageUpload={handleReUpload}
                    initialImage={data.imageUrl ? toAssetUrl(data.imageUrl) : (mission_id ? toAssetUrl(`/data/missions/${mission_id}/artifacts/input_image.jpg`) : undefined)}
                    isAnalyzing={loading || ['PENDING', 'IN_PROGRESS'].includes(missionStatus || '')}
                />
            </div>

            {/* Chapter 2: Visual Inspection */}
            {data.qualityReport && data.imageUrl && (
                <div id="visual-inspection" className="min-h-screen snap-start">
                    <VisualInspection
                        qualityData={data.qualityReport}
                        imageUrl={data.imageUrl}
                    />
                </div>
            )}

            {/* Chapter 3: Maker's Mark */}
            {data.trustProfile && (
                <div id="makers-mark" className="min-h-screen snap-start">
                    <MakersMark
                        trustData={data.trustProfile}
                        onInputChange={handleSaveMakerProfile}
                    />
                </div>
            )}

            {/* Chapter 4: Working Draft */}
            {data.listingDraft && data.imageUrl && (
                <div id="working-draft" className="min-h-screen snap-start">
                    <WorkingDraft
                        draftData={data.listingDraft}
                        imageUrl={data.imageUrl}
                        onFieldEdit={handleSaveListingDraft}
                    />
                </div>
            )}

            {/* Chapter 5: Curator's Seal */}
            {data.readinessReport && (
                <div id="curators-seal" className="min-h-screen snap-start">
                    <CuratorsSeal
                        readinessData={data.readinessReport}
                        onSeal={handleSealMission}
                        onCreateVersion={handleCreateVersion}
                        isSealed={isSealed}
                    />
                </div>
            )}

            {/* Calm inline message if chapters are pending */}
            {!hasSomeData && (
                <div className="max-w-3xl mx-auto py-20 text-center">
                    <p className="text-sm text-muted-foreground font-light italic">
                        {t("studio.page.sections_appear_ready")}
                    </p>
                </div>
            )}

            {/* Partial data message */}
            {hasSomeData && !allDataLoaded && missionStatus !== 'IN_PROGRESS' && (
                <div className="max-w-3xl mx-auto py-12 text-center border-t border-stone-200">
                    <p className="text-xs text-muted-foreground/60 uppercase tracking-wider mb-2">
                        {t("studio.page.remaining_sections")}
                    </p>
                    <p className="text-sm text-muted-foreground font-light">
                        {!data.qualityReport && `${t("nav.visual_inspection")} • `}
                        {!data.trustProfile && `${t("nav.makers_mark")} • `}
                        {!data.listingDraft && `${t("nav.working_draft")} • `}
                        {!data.readinessReport && t("nav.curators_seal")}
                    </p>
                </div>
            )}
        </div>
    )
}

