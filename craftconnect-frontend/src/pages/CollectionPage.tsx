import { useEffect, useState } from "react"
import { useNavigate } from "react-router-dom"
import { useTranslation } from "react-i18next"
import { PrivateCollection } from "@/components/private-collection"
import type { CatalogEntry } from "@/types/private-collection"

import { apiFetch } from "@/lib/api"
import { toast } from "@/hooks/use-toast"

interface Mission {
    mission_id: string
    status: string
    thumbnail?: string
    created_at?: string
    title?: string
}

export default function CollectionPage() {
    const { t } = useTranslation()
    const navigate = useNavigate()
    const [entries, setEntries] = useState<CatalogEntry[]>([])
    const [loading, setLoading] = useState(true)
    const [error, setError] = useState<string | null>(null)

    useEffect(() => {
        const run = async () => {
            try {
                setError(null)
                const res = await apiFetch("/api/missions")
                if (!res.ok) throw new Error("Failed to load missions")
                const data: Mission[] = await res.json()

                // Filter for sealed/curated missions
                const sealedMissions = data.filter(
                    (m) => m.status === "CURATED_CATALOG" || m.status === "COMPLETED"
                )

                // Transform to CatalogEntry format
                const catalogEntries: CatalogEntry[] = sealedMissions.map((m, index) => ({
                    catalog_entry_id: `CC-${String(index + 1).padStart(3, '0')}`,
                    mission_id: m.mission_id,
                    title: m.title || "Untitled Work",
                    image_url: m.thumbnail || "/placeholder.svg",
                    cataloged_date: m.created_at || new Date().toISOString(),
                    state: "sealed" as const
                }))

                setEntries(catalogEntries)
            } catch (err) {
                console.error(err)
                setEntries([])
                setError(err instanceof Error ? err.message : t("collection.error.load"))
            } finally {
                setLoading(false)
            }
        }

        void run()
    }, [])

    const handleEntryClick = (entryId: string) => {
        // Find the mission_id for this entry
        const entry = entries.find(e => e.catalog_entry_id === entryId)
        if (entry?.mission_id) {
            navigate(`/report/${entry.mission_id}`)
        }
    }

    const handleCreateNew = () => {
        navigate("/mission/new")
    }

    const handleDeleteEntry = async (entryId: string) => {
        const entry = entries.find((e) => e.catalog_entry_id === entryId)
        if (!entry?.mission_id) return

        const ok = window.confirm(t("collection.alert.delete_entry", { title: entry.title }))
        if (!ok) return

        const previous = entries
        setEntries((prev) => prev.filter((e) => e.catalog_entry_id !== entryId))

        try {
            const res = await apiFetch(`/api/mission/${entry.mission_id}?force=true`, { method: "DELETE" })
            if (!res.ok) {
                if (res.status === 401) {
                    throw new Error('Unauthorized (missing API key). Set VITE_API_KEY in craftconnect-frontend/.env.local to match STUDIO_API_KEY.')
                }
                const detail = await res.text().catch(() => "")
                throw new Error(detail || "Failed to delete entry")
            }
            toast({ title: t("collection.toast.deleted"), description: entry.title })
        } catch (e) {
            setEntries(previous)
            toast({
                title: t("collection.toast.delete_failed"),
                description: e instanceof Error ? e.message : t("collection.toast.delete_failed"),
                variant: "destructive",
            })
        }
    }

    const handleDeleteAll = async () => {
        const ok = window.confirm(t("collection.alert.delete_all"))
        if (!ok) return

        const previous = entries
        setEntries([])

        try {
            const res = await apiFetch(
                `/api/missions?confirm=DELETE_ALL&include_sealed=true`,
                { method: "DELETE" },
            )
            if (!res.ok) {
                if (res.status === 401) {
                    throw new Error('Unauthorized (missing API key). Set VITE_API_KEY in craftconnect-frontend/.env.local to match STUDIO_API_KEY.')
                }
                const detail = await res.text().catch(() => "")
                throw new Error(detail || "Failed to delete collection")
            }
            toast({ title: t("collection.toast.clean_success") })
        } catch (e) {
            setEntries(previous)
            toast({
                title: t("collection.toast.clean_failed"),
                description: e instanceof Error ? e.message : t("collection.toast.clean_failed"),
                variant: "destructive",
            })
        }
    }

    if (loading) {
        return (
            <div className="min-h-screen bg-canvas flex items-center justify-center">
                <div className="text-center space-y-4">
                    <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-terracotta mx-auto"></div>
                    <p className="text-muted-foreground font-light">{t("collection.loading")}</p>
                </div>
            </div>
        )
    }

    if (error) {
        return (
            <div className="min-h-screen bg-canvas flex items-center justify-center p-8">
                <div className="max-w-md w-full bg-white border border-stone-200 rounded-xl p-6 text-center space-y-3">
                    <h1 className="text-xl font-serif text-midnight-indigo">{t("collection.error.load")}</h1>
                    <p className="text-sm text-stone-500">{error}</p>
                </div>
            </div>
        )
    }

    return (
        <div className="p-8 md:p-12">
            <PrivateCollection
                entries={entries}
                onEntryClick={handleEntryClick}
                onCreateNew={handleCreateNew}
                onDeleteEntry={handleDeleteEntry}
                onDeleteAll={handleDeleteAll}
            />
        </div>
    )
}
