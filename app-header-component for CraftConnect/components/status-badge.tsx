import { cn } from "@/lib/utils"

interface StatusBadgeProps {
  status: "pending" | "running" | "success" | "failed"
  className?: string
}

export function StatusBadge({ status, className }: StatusBadgeProps) {
  const variants = {
    pending: "bg-gray-100 text-gray-600 border-gray-300",
    running: "bg-gradient-to-r from-[#008B8B] to-[#20B2AA] text-white border-[#008B8B]",
    success: "bg-gradient-to-r from-[#6B8E23] to-[#8FBC8F] text-white border-[#6B8E23]",
    failed: "bg-gradient-to-r from-[#DC143C] to-[#F08080] text-white border-[#DC143C]",
  }

  const labels = {
    pending: "Pending",
    running: "Running",
    success: "Success",
    failed: "Failed",
  }

  return (
    <span
      className={cn(
        "inline-flex items-center px-3 py-1 rounded-full text-xs font-semibold border shadow-sm",
        variants[status],
        className,
      )}
    >
      {labels[status]}
    </span>
  )
}
