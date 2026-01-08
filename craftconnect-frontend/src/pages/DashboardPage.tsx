import { useEffect, useState } from "react"
import { useTranslation } from "react-i18next"
import { useNavigate } from "react-router-dom"
import { MissionCard } from "@/components/mission-card"
import { Button } from "@/components/ui/button"
import { GlassCard } from "@/components/ui/glass-card"
import { ArrowRight, Plus, Loader2 } from "lucide-react"

interface Mission {
    mission_id: string
    status: "pending" | "running" | "success" | "failed" | "COMPLETED" | "IN_PROGRESS" | "UNKNOWN"
    thumbnail?: string
    created_at?: string
    title?: string
}

export default function DashboardPage() {
    const { t } = useTranslation()
    const navigate = useNavigate()
    const [missions, setMissions] = useState<Mission[]>([])
    const [loading, setLoading] = useState(true)

    useEffect(() => {
        fetch("/api/missions")
            .then((res) => {
                if (!res.ok) throw new Error("Failed to load missions")
                return res.json()
            })
            .then((data) => {
                // Ensure data is array
                const safeData = Array.isArray(data) ? data : []
                setMissions(safeData)
                setLoading(false)
            })
            .catch((err) => {
                console.error(err)
                setMissions([])
                setLoading(false)
            })
    }, [])

    return (
        <div className="flex flex-col gap-8 pb-20">
            {/* Header Section */}
            <div className="flex flex-col md:flex-row justify-between items-start md:items-end gap-6 animate-fade-up">
                <div className="space-y-2 max-w-2xl">
                    <h1 className="text-4xl md:text-5xl font-serif font-medium text-midnight-indigo tracking-tight">
                        {t("dashboard.title", "Artisan Studio")}
                    </h1>
                    <p className="text-lg text-muted-foreground font-light leading-relaxed">
                        {t("dashboard.subtitle", "Your private workspace for examining new pieces, documenting provenance, and preparing works for the collection.")}
                    </p>
                </div>
                <Button
                    size="lg"
                    className="bg-terracotta hover:bg-terracotta-dark text-white rounded-full px-8 shadow-lg shadow-terracotta/20 shrink-0 transition-all hover:scale-105"
                    onClick={() => navigate("/mission/new")}
                >
                    <Plus className="mr-2 h-5 w-5" />
                    {t("dashboard.cta", "Examine New Work")}
                </Button>
            </div>

            {/* Content Area */}
            {loading ? (
                <div className="w-full h-64 flex flex-col items-center justify-center text-muted-foreground gap-3 animate-pulse">
                    <Loader2 className="h-8 w-8 animate-spin text-terracotta" />
                    <p>Loading your missions...</p>
                </div>
            ) : missions.length > 0 ? (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8 animate-fade-up" style={{ animationDelay: "100ms" }}>
                    {missions.map((mission) => (
                        <MissionCard
                            key={mission.mission_id}
                            missionId={mission.mission_id}
                            imageUrl={mission.thumbnail || "/placeholder.svg"}
                            status={mission.status}
                            timestamp={mission.created_at || "Just now"}
                            title={mission.title}
                            onViewReport={() => navigate(['success', 'COMPLETED'].includes(mission.status) ? `/report/${mission.mission_id}` : `/studio/${mission.mission_id}`)}
                        />
                    ))}

                    {/* Add New Card (Inline) */}
                    <GlassCard
                        className="flex flex-col items-center justify-center gap-4 border-2 border-dashed border-terracotta/20 bg-terracotta/5 hover:bg-terracotta/10 cursor-pointer group min-h-[300px]"
                        onClick={() => navigate("/mission/new")}
                    >
                        <div className="h-12 w-12 rounded-full bg-terracotta/10 flex items-center justify-center text-terracotta group-hover:scale-110 transition-transform">
                            <Plus className="h-6 w-6" />
                        </div>
                        <p className="font-serif text-lg text-terracotta font-medium">Examine New Work</p>
                    </GlassCard>
                </div>
            ) : (
                <GlassCard className="flex flex-col items-center justify-center py-20 px-4 text-center animate-fade-up">
                    <div className="h-16 w-16 rounded-full bg-mist-grey flex items-center justify-center mb-6">
                        <Plus className="h-8 w-8 text-muted-foreground" />
                    </div>
                    <h3 className="text-2xl font-serif text-midnight-indigo mb-2">No missions yet</h3>
                    <p className="text-muted-foreground max-w-md mb-8">
                        Upload your first product images to verify marketplace readiness and generate a sales story.
                    </p>
                    <Button
                        size="lg"
                        className="bg-terracotta hover:bg-terracotta-dark text-white rounded-full px-8"
                        onClick={() => navigate("/mission/new")}
                    >
                        Start First Analysis <ArrowRight className="ml-2 h-4 w-4" />
                    </Button>
                </GlassCard>
            )}
        </div>
    )
}
