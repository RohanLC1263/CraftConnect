"use client"

import { useEffect, useState } from "react"
import { useTranslation } from "react-i18next"
import { useNavigate } from "react-router-dom"
import { Button } from "@/components/ui/button"
import { Plus, Clock, FileText, ExternalLink, Trash2 } from "lucide-react"

import { apiFetch } from "@/lib/api"
import { toast } from "@/hooks/use-toast"

interface MissionSummary {
    mission_id: string
    title: string
    status: string
    thumbnail: string | null
    created_at: string
}

export default function DashboardPage() {
    const { t, i18n } = useTranslation()
    const navigate = useNavigate()
    const [missions, setMissions] = useState<MissionSummary[]>([])
    const [loading, setLoading] = useState(true)
    const [error, setError] = useState<string | null>(null)

    const handleDeleteMission = async (mission: MissionSummary) => {
        const isSealed = mission.status?.toUpperCase() === "CURATED_CATALOG"
        const ok = window.confirm(
            isSealed
                ? t("dashboard.alert.delete_sealed", { title: mission.title })
                : t("dashboard.alert.delete_mission", { title: mission.title })
        )
        if (!ok) return

        const previous = missions
        setMissions((prev) => prev.filter((m) => m.mission_id !== mission.mission_id))

        try {
            const forceParam = isSealed ? "?force=true" : ""
            const res = await apiFetch(`/api/mission/${mission.mission_id}${forceParam}`, { method: "DELETE" })
            if (!res.ok) {
                if (res.status === 401) {
                    throw new Error(`${t("error.unauthorized")} (${t("error.missing_api_key")})`)
                }
                const detail = await res.text().catch(() => "")
                throw new Error(detail || t("dashboard.toast.delete_failed"))
            }
            toast({ title: t("dashboard.toast.deleted"), description: mission.title })
        } catch (e) {
            setMissions(previous)
            toast({
                title: t("dashboard.toast.delete_failed"),
                description: e instanceof Error ? e.message : t("dashboard.toast.delete_failed"),
                variant: "destructive",
            })
        }
    }

    const handleDeleteAll = async () => {
        const ok = window.confirm(t("dashboard.alert.delete_all"))
        if (!ok) return

        const previous = missions
        setMissions([])

        try {
            const res = await apiFetch(
                `/api/missions?confirm=DELETE_ALL&include_sealed=true`,
                { method: "DELETE" },
            )
            if (!res.ok) {
                if (res.status === 401) {
                    throw new Error(`${t("error.unauthorized")} (${t("error.missing_api_key")})`)
                }
                const detail = await res.text().catch(() => "")
                throw new Error(detail || t("dashboard.toast.delete_failed"))
            }
            toast({ title: t("dashboard.toast.all_deleted") })
        } catch (e) {
            setMissions(previous)
            toast({
                title: t("dashboard.toast.delete_failed"),
                description: e instanceof Error ? e.message : t("dashboard.toast.delete_failed"),
                variant: "destructive",
            })
        }
    }

    useEffect(() => {
        const fetchMissions = async () => {
            try {
                setError(null)
                const res = await apiFetch("/api/missions")
                if (res.ok) {
                    const data = await res.json()
                    const sorted = data.sort((a: any, b: any) =>
                        new Date(b.created_at || 0).getTime() - new Date(a.created_at || 0).getTime()
                    )
                    setMissions(sorted)
                } else {
                    setError(t("collection.error.load_missions"))
                }
            } catch (error) {
                console.error("Failed to fetch missions", error)
                setError(t("collection.error.load_missions"))
            } finally {
                setLoading(false)
            }
        }
        fetchMissions()
    }, [])

    const getStatusLabel = (status: string) => {
        const s = status.toUpperCase()
        if (s === "CURATED_CATALOG") return t("mission.status.completed")
        if (s === "COMPLETED") return t("mission.status.progress")
        if (s === "FAILED") return t("mission.status.failed")
        if (s === "PENDING" || s === "CREATED") return t("mission.status.pending")
        return t("mission.status.progress")
    }

    const formatRelativeTime = (value: string) => {
        if (!value) return t("dashboard.card.unknown_time")

        const date = new Date(value)
        if (Number.isNaN(date.getTime())) return t("dashboard.card.unknown_time")

        const diffMs = date.getTime() - Date.now()
        const diffMinutes = Math.round(diffMs / (1000 * 60))
        const absMinutes = Math.abs(diffMinutes)
        const formatter = new Intl.RelativeTimeFormat(i18n.language || "en", { numeric: "auto" })

        if (absMinutes < 60) return formatter.format(diffMinutes, "minute")

        const diffHours = Math.round(diffMinutes / 60)
        if (Math.abs(diffHours) < 24) return formatter.format(diffHours, "hour")

        const diffDays = Math.round(diffHours / 24)
        if (Math.abs(diffDays) < 30) return formatter.format(diffDays, "day")

        const diffMonths = Math.round(diffDays / 30)
        if (Math.abs(diffMonths) < 12) return formatter.format(diffMonths, "month")

        const diffYears = Math.round(diffDays / 365)
        return formatter.format(diffYears, "year")
    }

    const handleMissionClick = (m: MissionSummary) => {
        navigate(`/studio/${m.mission_id}`)
    }

    return (
        <div className="flex flex-col items-start justify-start px-8 pt-8 pb-12 md:px-12 md:pt-8 md:pb-12 min-h-[calc(100vh-80px)] animate-fade-up max-w-7xl mx-auto w-full">
            <div className="flex justify-between items-center w-full mb-12">
                <div>
                    <h1 className="text-4xl font-serif text-midnight-indigo tracking-tight font-medium mb-2">
                        {t("dashboard.title")}
                    </h1>
                    <p className="text-muted-foreground">
                        {t("dashboard.subtitle")}
                    </p>
                </div>
                <div className="flex items-center gap-3">
                    {missions.length > 0 && (
                        <Button
                            size="lg"
                            variant="destructive"
                            className="rounded-full px-6 shadow-lg transition-all hover:scale-105"
                            onClick={handleDeleteAll}
                        >
                            <Trash2 className="mr-2 h-5 w-5" />
                            {t("dashboard.btn.delete_all")}
                        </Button>
                    )}
                    <Button
                        size="lg"
                        className="h-auto min-h-10 bg-terracotta hover:bg-terracotta-dark text-white rounded-full px-8 py-3 leading-[1.35] shadow-lg transition-all hover:scale-105"
                        onClick={() => navigate("/mission/new")}
                    >
                        <Plus className="mr-2 h-5 w-5" />
                        {t("dashboard.cta")}
                    </Button>
                </div>
            </div>

            {loading ? (
                <div className="w-full flex justify-center py-20">
                    <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-terracotta"></div>
                </div>
            ) : error ? (
                <div className="flex flex-col items-center justify-center w-full bg-stone-50 rounded-2xl p-16 border border-stone-200">
                    <h3 className="text-xl font-semibold text-stone-700 mb-2">{t("error.generic")}</h3>
                    <p className="text-stone-500 max-w-md text-center">{error}</p>
                </div>
            ) : missions.length === 0 ? (
                <div className="flex flex-col items-center justify-center w-full bg-stone-50 rounded-2xl p-16 border-2 border-dashed border-stone-200">
                    <div className="w-16 h-16 bg-stone-100 rounded-full flex items-center justify-center mb-4 text-stone-400">
                        <FileText size={32} />
                    </div>
                    <h3 className="text-xl font-semibold text-stone-600 mb-2">{t("dashboard.no_missions")}</h3>
                    <Button
                        variant="outline"
                        className="h-auto min-h-10 py-3 leading-[1.35]"
                        onClick={() => navigate("/mission/new")}
                    >
                        {t("dashboard.cta")}
                    </Button>
                </div>
            ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 w-full">
                    {missions.map((m) => (
                        <div
                            key={m.mission_id}
                            className="group bg-white rounded-xl border border-stone-200 overflow-hidden hover:shadow-xl transition-all duration-300 hover:-translate-y-1 relative text-left"
                        >
                            <button
                                type="button"
                                onClick={(e) => {
                                    e.preventDefault()
                                    e.stopPropagation()
                                    void handleDeleteMission(m)
                                }}
                                className="absolute top-3 left-3 z-10 inline-flex items-center justify-center h-9 w-9 rounded-full bg-white/90 backdrop-blur-md border border-stone-200 text-stone-700 hover:bg-white hover:text-red-600 transition-colors shadow-sm"
                                aria-label={`${t("dashboard.card.delete")} ${m.title}`}
                                title={t("dashboard.card.delete")}
                            >
                                <Trash2 size={16} />
                            </button>

                            <button
                                onClick={() => handleMissionClick(m)}
                                className="block w-full cursor-pointer"
                                type="button"
                            >
                                <div className="h-48 bg-stone-100 relative overflow-hidden">
                                    {m.thumbnail ? (
                                        <img
                                            src={m.thumbnail}
                                            alt={m.title}
                                            className="w-full h-full object-cover transition-transform duration-700 group-hover:scale-110"
                                            onError={(e) => (e.currentTarget.src = "/placeholder.svg")}
                                        />
                                    ) : (
                                        <div className="w-full h-full flex items-center justify-center text-stone-300">
                                            <FileText size={48} />
                                        </div>
                                    )}
                                    <div className="absolute top-3 right-3">
                                        <span className={`px-3 py-1 text-xs font-bold rounded-full backdrop-blur-md ${["SUCCESS", "CURATED_CATALOG"].includes(m.status.toUpperCase())
                                            ? "bg-green-100/90 text-green-800"
                                            : m.status.toUpperCase() === "FAILED"
                                                ? "bg-red-100/90 text-red-800"
                                                : "bg-amber-100/90 text-amber-800"
                                            }`}>
                                            {getStatusLabel(m.status)}
                                        </span>
                                    </div>
                                </div>
                                <div className="p-5">
                                    <h3 className="font-serif text-xl font-medium text-midnight-indigo mb-2 line-clamp-1 group-hover:text-terracotta transition-colors">
                                        {m.title}
                                    </h3>
                                    <div className="flex items-center text-sm text-muted-foreground gap-4">
                                        <div className="flex items-center gap-1">
                                            <Clock size={14} />
                                            <span>{formatRelativeTime(m.created_at)}</span>
                                        </div>
                                        <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity text-terracotta font-medium ml-auto">
                                            <span>{t("dashboard.status.open")}</span>
                                            <ExternalLink size={14} />
                                        </div>
                                    </div>
                                </div>
                            </button>
                        </div>
                    ))}
                </div>
            )}
        </div>
    )
}

