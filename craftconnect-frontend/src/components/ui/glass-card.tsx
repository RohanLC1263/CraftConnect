import { cn } from "@/lib/utils"

interface GlassCardProps extends React.HTMLAttributes<HTMLDivElement> {
    variant?: "default" | "active"
    children: React.ReactNode
}

export function GlassCard({ className, variant = "default", children, ...props }: GlassCardProps) {
    return (
        <div
            className={cn(
                "relative overflow-hidden rounded-xl border transition-all duration-300",
                // Base Style: White/Mist-Grey gradient with subtle shadow
                "bg-white/80 backdrop-blur-sm shadow-sm",
                // Border Logic: Warm Stone
                "border-stone-200",
                // Variant Logic
                variant === "active" && "border-terracotta/30 ring-4 ring-terracotta/5 shadow-md",
                className
            )}
            {...props}
        >
            {/* Top Highlight for 'Glass' effect */}
            <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-white/50 to-transparent opacity-50" />

            {/* Content */}
            <div className="relative p-6">
                {children}
            </div>
        </div>
    )
}
