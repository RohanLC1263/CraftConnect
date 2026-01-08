import { Card } from "./card"
import { cn } from "@/lib/utils"
import { AlertCircle } from "lucide-react"

interface AuthenticityBadgeProps {
  score: number // 0-100
  warnings?: string[]
  className?: string
}

export function AuthenticityBadge({ score, warnings, className }: AuthenticityBadgeProps) {
  // Determine color based on score
  const getScoreColor = (score: number) => {
    if (score >= 80) return { stroke: "#6B8E23", text: "text-[#6B8E23]", bg: "from-[#6B8E23] to-[#8FBC8F]" }
    if (score >= 60) return { stroke: "#FFB347", text: "text-[#FFB347]", bg: "from-[#FFB347] to-[#FFA500]" }
    if (score >= 40) return { stroke: "#FF6347", text: "text-[#FF6347]", bg: "from-[#FF6347] to-[#DC143C]" }
    return { stroke: "#DC143C", text: "text-[#DC143C]", bg: "from-[#DC143C] to-[#8B0000]" }
  }

  const colors = getScoreColor(score)
  const circumference = 2 * Math.PI * 45 // radius = 45
  const offset = circumference - (score / 100) * circumference

  return (
    <Card className={cn("text-center", className)}>
      <div className="flex flex-col items-center gap-4">
        {/* Circular Score Ring */}
        <div className="relative w-32 h-32">
          <svg className="w-full h-full transform -rotate-90" viewBox="0 0 100 100">
            {/* Background circle */}
            <circle cx="50" cy="50" r="45" fill="none" stroke="#f3f4f6" strokeWidth="8" />
            {/* Score circle */}
            <circle
              cx="50"
              cy="50"
              r="45"
              fill="none"
              stroke={colors.stroke}
              strokeWidth="8"
              strokeLinecap="round"
              strokeDasharray={circumference}
              strokeDashoffset={offset}
              className="transition-all duration-1000 ease-out"
            />
          </svg>
          {/* Score text */}
          <div className="absolute inset-0 flex flex-col items-center justify-center">
            <span className={cn("text-3xl font-bold", colors.text)}>{score}</span>
            <span className="text-xs text-gray-500 font-semibold">/ 100</span>
          </div>
        </div>

        <div className="w-full">
          <div className={cn("inline-block px-4 py-2 rounded-lg bg-gradient-to-r text-white font-bold", colors.bg)}>
            Authenticity Score
          </div>
        </div>

        {/* Warnings Section */}
        {warnings && warnings.length > 0 && (
          <div className="w-full mt-2 space-y-2">
            <div className="flex items-center gap-2 text-[#DC143C] font-semibold text-sm">
              <AlertCircle className="w-4 h-4" />
              <span>Warnings</span>
            </div>
            <ul className="space-y-1 text-left">
              {warnings.map((warning, index) => (
                <li key={index} className="text-sm text-gray-700 flex gap-2 items-start">
                  <span className="text-[#DC143C] mt-0.5">•</span>
                  <span className="leading-relaxed">{warning}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </Card>
  )
}
