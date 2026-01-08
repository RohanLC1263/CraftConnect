import type { ReactNode } from "react"
import { cn } from "@/lib/utils"

interface CardProps {
  children: ReactNode
  className?: string
  header?: ReactNode
}

export function Card({ children, className, header }: CardProps) {
  return (
    <div
      className={cn(
        "bg-white rounded-2xl shadow-[0_4px_20px_rgba(210,105,30,0.15)] transition-all duration-300 hover:shadow-[0_8px_30px_rgba(210,105,30,0.25)] hover:-translate-y-1",
        className,
      )}
    >
      {header && <div className="px-6 py-4 border-b border-[#FFE4B5]">{header}</div>}
      <div className="p-6">{children}</div>
    </div>
  )
}
