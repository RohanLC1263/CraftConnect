"use client"

import { Card } from "@/components/card"
import { cn } from "@/lib/utils"
import { TrendingUp, AlertCircle, DollarSign, BarChart3 } from "lucide-react"

interface MarketIntelCardProps {
    status: string // "READY" | "INSUFFICIENT_DATA" | etc.
    priceRange: {
        min: number | null
        max: number | null
        currency?: string
    } | null
    confidence: number
    insights: string[]
    className?: string
}

export function MarketIntelCard({
    status,
    priceRange,
    confidence,
    insights,
    className,
}: MarketIntelCardProps) {
    const isInsufficient = status === "INSUFFICIENT_DATA" || !priceRange?.min

    if (isInsufficient) {
        return (
            <Card className={cn("p-6 bg-gradient-to-br from-stone-100 to-stone-50 border-stone-300", className)}>
                <div className="flex items-start gap-4">
                    <div className="w-12 h-12 rounded-full bg-stone-200 flex items-center justify-center">
                        <AlertCircle className="w-6 h-6 text-stone-500" />
                    </div>
                    <div className="flex-1">
                        <h3 className="text-xl font-serif font-bold text-stone-600 mb-1">Market Intelligence</h3>
                        <p className="text-sm text-stone-500 mb-4">
                            Insufficient data to provide reliable pricing recommendations.
                        </p>
                        <div className="bg-white border border-stone-200 rounded-lg p-4">
                            <p className="text-xs uppercase tracking-wide text-stone-400 font-semibold mb-2">Why this happens</p>
                            <ul className="space-y-1 text-sm text-stone-600">
                                {insights.length > 0 ? (
                                    insights.map((insight, i) => (
                                        <li key={i} className="flex items-start gap-2">
                                            <span className="w-1.5 h-1.5 bg-stone-400 rounded-full mt-1.5 flex-shrink-0" />
                                            {insight}
                                        </li>
                                    ))
                                ) : (
                                    <>
                                        <li className="flex items-start gap-2">
                                            <span className="w-1.5 h-1.5 bg-stone-400 rounded-full mt-1.5 flex-shrink-0" />
                                            Market data for this craft type may be limited
                                        </li>
                                        <li className="flex items-start gap-2">
                                            <span className="w-1.5 h-1.5 bg-stone-400 rounded-full mt-1.5 flex-shrink-0" />
                                            Additional product details needed for accurate pricing
                                        </li>
                                    </>
                                )}
                            </ul>
                        </div>
                    </div>
                </div>
            </Card>
        )
    }

    const currency = priceRange?.currency || "INR"
    const confidencePercent = Math.round(confidence * 100)

    return (
        <Card className={cn("p-6 bg-gradient-to-br from-emerald-50 to-teal-50/50", className)}>
            <h3 className="text-xl font-serif font-bold text-[#008B8B] mb-4 flex items-center gap-2">
                <BarChart3 className="w-5 h-5" />
                Market Intelligence
            </h3>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {/* Price Range */}
                <div className="bg-white rounded-xl p-5 border border-emerald-200 shadow-sm">
                    <p className="text-xs uppercase tracking-wide text-stone-500 font-semibold mb-2">Estimated Value</p>
                    <div className="flex items-baseline gap-2">
                        <DollarSign className="w-6 h-6 text-emerald-600" />
                        <span className="text-3xl font-bold text-emerald-700">
                            {currency} {priceRange?.min?.toLocaleString() || "?"}
                        </span>
                        {priceRange?.max && priceRange.max !== priceRange.min && (
                            <>
                                <span className="text-lg text-stone-400">-</span>
                                <span className="text-3xl font-bold text-emerald-700">
                                    {priceRange.max.toLocaleString()}
                                </span>
                            </>
                        )}
                    </div>
                    <div className="mt-3 flex items-center gap-2">
                        <div className="flex-1 h-2 bg-stone-200 rounded-full overflow-hidden">
                            <div
                                className="h-full bg-emerald-500 rounded-full transition-all"
                                style={{ width: `${confidencePercent}%` }}
                            />
                        </div>
                        <span className="text-xs text-stone-500">{confidencePercent}% confidence</span>
                    </div>
                </div>

                {/* Insights */}
                <div className="bg-white rounded-xl p-5 border border-teal-200 shadow-sm">
                    <p className="text-xs uppercase tracking-wide text-stone-500 font-semibold mb-2">Market Insights</p>
                    {insights.length > 0 ? (
                        <ul className="space-y-2">
                            {insights.slice(0, 4).map((insight, i) => (
                                <li key={i} className="flex items-start gap-2 text-sm text-stone-700">
                                    <TrendingUp className="w-4 h-4 text-teal-600 mt-0.5 flex-shrink-0" />
                                    {insight}
                                </li>
                            ))}
                        </ul>
                    ) : (
                        <p className="text-sm text-stone-500 italic">No specific insights available for this craft.</p>
                    )}
                </div>
            </div>
        </Card>
    )
}
