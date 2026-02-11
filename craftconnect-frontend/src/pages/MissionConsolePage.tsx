import { useEffect, useState } from "react"
import { useParams, useNavigate } from "react-router-dom"
import { supabase } from "@/lib/supabase"
import { PageContainer } from "@/components/page-container"
import { MissionProgressBar } from "@/components/mission-progress-bar"
import { AgentDetailCard } from "@/components/agent-detail-card"
import { Button } from "@/components/ui/button"

import { apiFetch } from "@/lib/api"

interface AgentRun {
    agent_name: string
    // Backend returns UPPERCASE, frontend used lowercase. Allowing both.
    status: "pending" | "running" | "success" | "failed" | "SUCCESS" | "FAILED" | "PENDING" | "RUNNING" | "PARTIAL" | "CURATED_CATALOG" | "WORKING_DRAFT"
    start_time?: string
    end_time?: string
    error_message?: string
}

interface MissionAuditTrail {
    // Backend returns READY_FOR_REVIEW, frontend used COMPLETED.
    global_status: "IN_PROGRESS" | "COMPLETED" | "FAILED" | "READY_FOR_REVIEW" | "SUCCESS" | "PARTIAL" | "CURATED_CATALOG" | "WORKING_DRAFT"
    agents: AgentRun[]
}

// Helper to normalize status for UI components
function normalizeStatus(status: string): "pending" | "running" | "success" | "failed" {
    const s = status.toLowerCase()
    if (s === "success" || s === "completed" || s === "ready_for_review" || s === "curated_catalog" || s === "partial") return "success"
    if (s === "failed") return "failed"
    if (s === "running" || s === "in_progress" || s === "working_draft") return "running"
    return "pending"
}

export default function MissionConsolePage() {
    const { id } = useParams()
    const navigate = useNavigate()
    const [auditTrail, setAuditTrail] = useState<MissionAuditTrail | null>(null)

    const fetchStatus = async (signal?: AbortSignal) => {
        try {
            const res = await apiFetch(`/api/mission/${id}/status`, { signal })
            if (!res.ok) throw new Error("Mission not found")
            const data = await res.json()
            setAuditTrail(data)
        } catch (err) {
            // Ignore aborts
            if (signal?.aborted) return
            console.error("Polling error:", err)
        }
    }

    useEffect(() => {
        if (!id) return

        // Initial Fetch
        fetchStatus()

        // Realtime Subscription
        const channel = supabase
            .channel(`mission-${id}`)
            .on(
                'postgres_changes',
                {
                    event: '*',
                    schema: 'public',
                    table: 'missions',
                    filter: `id=eq.${id}`
                },
                (payload: any) => {
                    const newRow = payload.new
                    if (newRow) {
                        const status = newRow.status.toUpperCase()
                        const agents: AgentRun[] = []

                        if (newRow.result_json?.audit_trail?.steps_completed) {
                            newRow.result_json.audit_trail.steps_completed.forEach((step: string) => {
                                agents.push({
                                    agent_name: step,
                                    status: 'SUCCESS'
                                })
                            })
                        }

                        setAuditTrail({
                            global_status: status as any,
                            agents
                        })
                    }
                }
            )
            .subscribe()

        return () => {
            supabase.removeChannel(channel)
        }
    }, [id])

    // Determine current step index
    // If completed/ready_for_review, we show all as done (index 8/last)
    const isTerminal = ["COMPLETED", "READY_FOR_REVIEW", "FAILED", "SUCCESS", "PARTIAL", "CURATED_CATALOG"].includes(auditTrail?.global_status || "")
    const isSuccess = ["COMPLETED", "READY_FOR_REVIEW", "SUCCESS", "PARTIAL", "CURATED_CATALOG"].includes(auditTrail?.global_status || "")

    let currentStepIndex = 0
    if (auditTrail) {
        if (isSuccess) {
            currentStepIndex = 8 // All 9 steps (0-8) done
        } else {
            // Find first running or failed, or last success
            const idx = auditTrail.agents.findIndex(a => {
                const s = normalizeStatus(a.status)
                return s === "running" || s === "failed"
            })
            if (idx !== -1) {
                currentStepIndex = idx
            } else {
                // If all visited are success but not global terminal, maybe waiting for next?
                // Or just show the last one.
                currentStepIndex = auditTrail.agents.length > 0 ? auditTrail.agents.length - 1 : 0
            }
        }
    }

    const currentAgent = auditTrail?.agents[currentStepIndex] || auditTrail?.agents[auditTrail.agents.length - 1]

    if (!auditTrail) {
        return (
            <PageContainer>
                <div className="flex flex-col items-center justify-center min-h-[50vh] gap-4">
                    <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-[#D2691E]"></div>
                    <p className="text-[#8B4513]">Initializing Mission Console...</p>
                </div>
            </PageContainer>
        )
    }

    return (
        <PageContainer>
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 py-8">
                {/* Left: Progress Stepper */}
                <div className="lg:col-span-4 h-fit sticky top-24">
                    <MissionProgressBar
                        currentStepIndex={currentStepIndex}
                        stepStatuses={auditTrail.agents.map(a => ({ status: normalizeStatus(a.status) }))}
                    />
                </div>

                {/* Right: Detail View */}
                <div className="lg:col-span-8 space-y-6">
                    <div className="flex items-center justify-between bg-white p-6 rounded-2xl shadow-sm">
                        <div>
                            <h1 className="text-2xl font-bold text-[#8B4513]">Mission {id}</h1>
                            <p className="text-gray-500">Started: {auditTrail.agents[0]?.start_time || "Pending"}</p>
                        </div>
                        {isSuccess && (
                            <Button
                                onClick={() => navigate(`/report/${id}`)}
                                className="bg-[#6B8E23] hover:bg-[#556B2F] text-white"
                            >
                                View Final Report
                            </Button>
                        )}
                        {auditTrail.global_status === "FAILED" && (
                            <Button
                                variant="destructive"
                                className="bg-red-600 text-white"
                            >
                                Mission Failed
                            </Button>
                        )}
                    </div>

                    <AgentDetailCard
                        agentName={currentAgent?.agent_name || "Initializing..."}
                        description={currentAgent?.error_message || (isSuccess ? "All tasks completed successfully." : "Processing artifact generation...")}
                        status={normalizeStatus(currentAgent?.status || "pending")}
                        showSpinner={!isTerminal && normalizeStatus(currentAgent?.status || "pending") === "running"}
                        className="w-full"
                    />

                    {/* Conservation Record Log */}
                    <div className="bg-[#FDFCF6] border border-[#E5E0D5] rounded-none p-6 shadow-sm font-mono text-xs text-stone-600 h-64 overflow-y-auto relative">
                        {/* Paper Texture Hint */}
                        <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-transparent via-stone-200 to-transparent opacity-30" />

                        <div className="flex flex-col gap-2">
                            <span className="text-stone-400 uppercase tracking-widest text-[10px] mb-2 border-b border-stone-100 pb-1">
                                System Conservation Log
                            </span>
                            {auditTrail.agents.map((a, i) => {
                                const st = normalizeStatus(a.status)
                                return (
                                    <div key={i} className="flex flex-col border-l-2 border-stone-100 pl-3 py-1">
                                        <div className="flex items-center gap-2">
                                            <span className={`w-1.5 h-1.5 rounded-full ${st === "success" ? "bg-stone-400" :
                                                st === "failed" ? "bg-red-400" : "bg-amber-400 animate-pulse"
                                                }`} />
                                            <span className="font-semibold text-stone-700">{a.agent_name}</span>
                                        </div>
                                        {(st === "success") ? (
                                            <span className="text-stone-500 italic pl-3.5">proceedings documented.</span>
                                        ) : st === "failed" ? (
                                            <span className="text-red-800 pl-3.5">Error: {a.error_message}</span>
                                        ) : (
                                            <span className="text-stone-400 pl-3.5">examining...</span>
                                        )}
                                    </div>
                                )
                            })}
                            {isSuccess && (
                                <div className="mt-4 p-2 bg-stone-100/50 text-stone-600 text-center uppercase tracking-widest text-[10px]">
                                    Record Sealed & Archived
                                </div>
                            )}
                            {auditTrail.global_status === "FAILED" && (
                                <div className="mt-4 p-2 bg-red-50 text-red-800 text-center uppercase tracking-widest text-[10px]">
                                    documentation halted
                                </div>
                            )}
                        </div>
                    </div>
                </div>
            </div>
        </PageContainer>
    )
}
