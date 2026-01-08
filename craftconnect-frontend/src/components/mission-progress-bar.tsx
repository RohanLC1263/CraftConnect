import { cn } from "@/lib/utils"

interface StepStatus {
  status: "pending" | "running" | "success" | "failed" | "COMPLETED" | "IN_PROGRESS" | "UNKNOWN"
}

interface MissionProgressBarProps {
  currentStepIndex: number
  stepStatuses: StepStatus[]
}

const steps = [
  { id: 1, label: "Ingest", icon: "📥" },
  { id: 2, label: "Vision", icon: "👁️" },
  { id: 3, label: "Heritage Search", icon: "🔍" },
  { id: 4, label: "Story", icon: "📖" },
  { id: 5, label: "Authenticity", icon: "✨" },
  { id: 6, label: "Market", icon: "💰" },
  { id: 7, label: "Packaging", icon: "📦" },
  { id: 8, label: "Media", icon: "🎨" },
  { id: 9, label: "QA", icon: "✅" },
]

export function MissionProgressBar({ currentStepIndex, stepStatuses }: MissionProgressBarProps) {
  return (
    <div className="flex flex-col gap-2 p-6 bg-white rounded-2xl shadow-[0_4px_20px_rgba(210,105,30,0.15)]">
      <h3 className="font-semibold text-lg text-[#8B4513] mb-2">Analysis Progress</h3>

      <div className="flex flex-col gap-1">
        {steps.map((step, index) => {
          const status = stepStatuses[index]?.status || "pending"
          const isCurrent = index === currentStepIndex
          const isPast = index < currentStepIndex

          return (
            <div key={step.id} className="flex items-center gap-3">
              {/* Step Indicator */}
              <div
                className={cn(
                  "flex items-center justify-center w-10 h-10 rounded-full font-semibold text-sm transition-all duration-300 flex-shrink-0",
                  status === "pending" && !isCurrent && "bg-gray-100 text-gray-500 border-2 border-gray-300",
                  status === "running" &&
                  "bg-gradient-to-br from-[#008B8B] to-[#20B2AA] text-white shadow-md animate-pulse",
                  status === "success" && "bg-gradient-to-br from-[#6B8E23] to-[#8FBC8F] text-white shadow-md",
                  status === "failed" && "bg-gradient-to-br from-[#DC143C] to-[#F08080] text-white shadow-md",
                  isCurrent && status === "pending" && "border-2 border-[#D2691E] bg-[#FFE4B5]",
                )}
              >
                <span role="img" aria-label={step.label}>
                  {step.icon}
                </span>
              </div>

              {/* Step Content */}
              <div className="flex-1 flex items-center gap-3">
                <div className="flex flex-col">
                  <span
                    className={cn(
                      "font-medium transition-colors duration-300",
                      status === "success" && "text-[#6B8E23]",
                      status === "running" && "text-[#008B8B] font-semibold",
                      status === "failed" && "text-[#DC143C]",
                      status === "pending" && !isCurrent && "text-gray-500",
                      isCurrent && status === "pending" && "text-[#D2691E] font-semibold",
                    )}
                  >
                    {step.label}
                  </span>
                </div>

                {/* Status Icon */}
                {status === "running" && (
                  <div className="w-4 h-4 border-2 border-[#008B8B] border-t-transparent rounded-full animate-spin" />
                )}
                {status === "success" && (
                  <svg className="w-5 h-5 text-[#6B8E23]" fill="currentColor" viewBox="0 0 20 20">
                    <path
                      fillRule="evenodd"
                      d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
                      clipRule="evenodd"
                    />
                  </svg>
                )}
                {status === "failed" && (
                  <svg className="w-5 h-5 text-[#DC143C]" fill="currentColor" viewBox="0 0 20 20">
                    <path
                      fillRule="evenodd"
                      d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z"
                      clipRule="evenodd"
                    />
                  </svg>
                )}
              </div>

              {/* Connector Line */}
              {index < steps.length - 1 && (
                <div
                  className={cn(
                    "absolute left-[2.45rem] w-0.5 h-10 -mb-10 transition-colors duration-300",
                    isPast || status === "success" ? "bg-gradient-to-b from-[#6B8E23] to-[#8FBC8F]" : "bg-gray-300",
                  )}
                  style={{ marginTop: "2.5rem" }}
                />
              )}
            </div>
          )
        })}
      </div>
    </div>
  )
}
