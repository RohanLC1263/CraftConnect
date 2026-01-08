"use client"

import Image from "next/image"
import { Card } from "./card"
import { StatusBadge } from "./status-badge"
import { Button } from "./button"

interface MissionCardProps {
  missionId: string
  imageUrl: string
  status: "pending" | "running" | "success" | "failed"
  timestamp: string
  onViewReport?: () => void
}

export function MissionCard({ missionId, imageUrl, status, timestamp, onViewReport }: MissionCardProps) {
  return (
    <Card className="overflow-hidden">
      <div className="flex flex-col gap-4">
        {/* Thumbnail Image */}
        <div className="relative w-full h-48 bg-gradient-to-br from-[#FFE4B5] to-[#FFF8DC] rounded-lg overflow-hidden">
          <Image src={imageUrl || "/placeholder.svg"} alt={`Mission ${missionId}`} fill className="object-cover" />
        </div>

        {/* Mission Info */}
        <div className="flex flex-col gap-3">
          <div className="flex items-start justify-between">
            <div className="flex flex-col gap-1">
              <h3 className="font-semibold text-lg text-[#8B4513]">Mission {missionId}</h3>
              <p className="text-sm text-gray-600">{timestamp}</p>
            </div>
            <StatusBadge status={status} />
          </div>

          {/* View Report Button */}
          <Button variant="primary" onClick={onViewReport} className="w-full">
            View Report
          </Button>
        </div>
      </div>
    </Card>
  )
}
