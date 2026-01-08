"use client"

import { GlassCard } from "@/components/ui/glass-card"
import { StatusBadge } from "@/components/status-badge"
import { Button } from "@/components/ui/button" // Switch to ShadCN button
import { Calendar, ArrowRight } from "lucide-react"

interface MissionCardProps {
  missionId: string
  imageUrl: string
  status: "pending" | "running" | "success" | "failed" | "COMPLETED" | "IN_PROGRESS" | "UNKNOWN"
  timestamp: string
  title?: string
  onViewReport?: () => void
}

export function MissionCard({ missionId, imageUrl, status, timestamp, title, onViewReport }: MissionCardProps) {
  return (
    <GlassCard className="flex flex-col h-full group hover:shadow-md transition-shadow">
      {/* Image / Thumbnail Area */}
      <div className="relative aspect-[4/3] w-full overflow-hidden rounded-lg bg-mist-grey mb-4 border border-border">
        {imageUrl && imageUrl !== "/placeholder.svg" ? (
          <img
            src={imageUrl}
            alt={`Mission ${missionId}`}
            className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-105"
          />
        ) : (
          <div className="flex h-full w-full flex-col items-center justify-center text-muted-foreground/60 bg-stone-100/50">
            <div className="h-10 w-10 border-2 border-dashed border-stone-300 rounded-full flex items-center justify-center mb-2">
              <span className="font-serif italic text-lg text-stone-400">?</span>
            </div>
            <span className="font-serif italic text-sm text-stone-500">Visuals Pending</span>
          </div>
        )}

        <div className="absolute top-3 right-3">
          <StatusBadge status={status} />
        </div>
      </div>

      {/* Content */}
      <div className="flex flex-col flex-1 gap-2">
        <div className="flex items-center justify-between">
          <span className="text-xs font-medium text-terracotta uppercase tracking-wider">
            ACCESSION #{missionId.substring(8, 14).toUpperCase()}
          </span>
          <span className="text-xs text-stone-400 flex items-center gap-1">
            <Calendar className="w-3 h-3" /> {timestamp}
          </span>
        </div>

        <h3 className="font-serif text-xl text-deep-charcoal leading-tight">
          {title || "Examination Record"}
        </h3>

        <div className="mt-auto pt-4">
          <Button
            variant="default"
            onClick={onViewReport}
            className="w-full bg-stone-100 hover:bg-stone-200 text-stone-700 hover:text-stone-900 border border-stone-200 rounded-md group/btn shadow-none transition-all"
          >
            Open Record <ArrowRight className="ml-2 w-4 h-4 transition-transform group-hover/btn:translate-x-1 opacity-60" />
          </Button>
        </div>
      </div>
    </GlassCard>
  )
}
