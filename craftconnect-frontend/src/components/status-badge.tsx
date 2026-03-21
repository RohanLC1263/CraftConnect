import { useTranslation } from "react-i18next"
import { cn } from "@/lib/utils"

interface StatusBadgeProps {
  status: "pending" | "running" | "success" | "failed" | "COMPLETED" | "IN_PROGRESS" | "UNKNOWN"
  className?: string
}

export function StatusBadge({ status, className }: StatusBadgeProps) {
  const { t } = useTranslation()

  const variants = {
    pending: "bg-gray-100 text-gray-600 border-gray-300",
    running: "bg-gradient-to-r from-[#008B8B] to-[#20B2AA] text-white border-[#008B8B]",
    success: "bg-gradient-to-r from-[#6B8E23] to-[#8FBC8F] text-white border-[#6B8E23]",
    failed: "bg-gradient-to-r from-[#DC143C] to-[#F08080] text-white border-[#DC143C]",
    COMPLETED: "bg-gradient-to-r from-[#008B8B] to-[#20B2AA] text-white border-[#008B8B]",
    IN_PROGRESS: "bg-gradient-to-r from-[#008B8B] to-[#20B2AA] text-white border-[#008B8B]",
    UNKNOWN: "bg-gray-100 text-gray-600 border-gray-300",
  }

  const labels = {
    pending: t("mission.status.pending"),
    running: t("mission.status.progress"),
    success: t("mission.status.completed"),
    failed: t("mission.status.failed"),
    COMPLETED: t("mission.status.progress"),
    IN_PROGRESS: t("mission.status.progress"),
    UNKNOWN: t("common.loading"),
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