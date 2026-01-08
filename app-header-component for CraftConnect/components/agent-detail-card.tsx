import { Card } from "./card"
import { StatusBadge } from "./status-badge"
import { Spinner } from "./spinner"
import { cn } from "@/lib/utils"

interface AgentDetailCardProps {
  agentName: string
  description: string
  status: "pending" | "running" | "success" | "failed"
  showSpinner?: boolean
  className?: string
}

export function AgentDetailCard({
  agentName,
  description,
  status,
  showSpinner = false,
  className,
}: AgentDetailCardProps) {
  return (
    <Card className={cn("border-l-4 border-l-[#008B8B]", className)}>
      <div className="flex items-start justify-between gap-4">
        <div className="flex-1 space-y-2">
          <div className="flex items-center gap-3">
            <h3 className="text-lg font-bold text-[#8B4513]">{agentName}</h3>
            {showSpinner && status === "running" && <Spinner size="sm" />}
          </div>
          <p className="text-sm text-gray-600 leading-relaxed">{description}</p>
        </div>
        <StatusBadge status={status} />
      </div>
    </Card>
  )
}
