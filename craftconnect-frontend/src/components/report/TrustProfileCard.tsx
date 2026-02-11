"use client"

import { Card } from "@/components/card"
import { cn } from "@/lib/utils"
import { Shield, Award, MapPin, Paintbrush, AlertTriangle } from "lucide-react"

interface TrustBadge {
    id: string
    label: string
    description: string
    confidence_type: string
}

interface ProfileSection {
    id: string
    title: string
    content: string | null
    source: string
}

interface MarketplaceFlag {
    marketplace: string
    message: string
    severity: string
}

interface TrustProfileCardProps {
    trustLevel: "LOW" | "MEDIUM" | "STRONG"
    trustDescription: string
    trustBadges: TrustBadge[]
    profileSections: ProfileSection[]
    marketplaceFlags: MarketplaceFlag[]
    positiveSignals: string[]
    className?: string
}

export function TrustProfileCard({
    trustLevel,
    trustDescription,
    trustBadges,
    profileSections,
    marketplaceFlags,
    positiveSignals,
    className,
}: TrustProfileCardProps) {
    const trustColors = {
        LOW: "bg-amber-100 text-amber-800 border-amber-300",
        MEDIUM: "bg-blue-100 text-blue-800 border-blue-300",
        STRONG: "bg-emerald-100 text-emerald-800 border-emerald-300",
    }

    const trustLabels = {
        LOW: "Building Trust",
        MEDIUM: "Verified Craft",
        STRONG: "Highly Trusted",
    }

    // Extract region and technique from profile sections
    const regionSection = profileSections.find((s) => s.id === "region_origin")
    const techniqueSection = profileSections.find((s) => s.id === "technique")

    return (
        <Card className={cn("p-6 bg-gradient-to-br from-stone-50 to-amber-50/30", className)}>
            <div className="flex items-start justify-between mb-6">
                <div>
                    <h3 className="text-xl font-serif font-bold text-[#8B4513] mb-1">Trust & Origin</h3>
                    <p className="text-sm text-stone-600">{trustDescription}</p>
                </div>
                <div
                    className={cn(
                        "px-4 py-2 rounded-full border font-semibold text-sm flex items-center gap-2",
                        trustColors[trustLevel]
                    )}
                >
                    <Shield className="w-4 h-4" />
                    {trustLabels[trustLevel]}
                </div>
            </div>

            {/* Key Metadata Grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-6">
                {regionSection?.content && (
                    <div className="flex items-start gap-3 p-3 bg-white rounded-lg border border-stone-200">
                        <MapPin className="w-5 h-5 text-[#D2691E] mt-0.5" />
                        <div>
                            <p className="text-xs uppercase tracking-wide text-stone-500 font-semibold">Region / Origin</p>
                            <p className="text-sm font-medium text-stone-800">{regionSection.content}</p>
                        </div>
                    </div>
                )}
                {techniqueSection?.content && (
                    <div className="flex items-start gap-3 p-3 bg-white rounded-lg border border-stone-200">
                        <Paintbrush className="w-5 h-5 text-[#008B8B] mt-0.5" />
                        <div>
                            <p className="text-xs uppercase tracking-wide text-stone-500 font-semibold">Technique</p>
                            <p className="text-sm font-medium text-stone-800">{techniqueSection.content}</p>
                        </div>
                    </div>
                )}
            </div>

            {/* Trust Badges */}
            {trustBadges.length > 0 && (
                <div className="mb-6">
                    <p className="text-xs uppercase tracking-wide text-stone-500 font-semibold mb-2">Verified Attributes</p>
                    <div className="flex flex-wrap gap-2">
                        {trustBadges.map((badge) => (
                            <span
                                key={badge.id}
                                className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-amber-100 text-amber-800 rounded-full text-xs font-medium"
                                title={badge.description}
                            >
                                <Award className="w-3 h-3" />
                                {badge.label}
                            </span>
                        ))}
                    </div>
                </div>
            )}

            {/* Positive Signals */}
            {positiveSignals.length > 0 && (
                <div className="mb-6">
                    <p className="text-xs uppercase tracking-wide text-stone-500 font-semibold mb-2">Positive Signals</p>
                    <ul className="space-y-1">
                        {positiveSignals.map((signal, i) => (
                            <li key={i} className="text-sm text-emerald-700 flex items-center gap-2">
                                <span className="w-1.5 h-1.5 bg-emerald-500 rounded-full" />
                                {signal}
                            </li>
                        ))}
                    </ul>
                </div>
            )}

            {/* Marketplace Advisories */}
            {marketplaceFlags.length > 0 && (
                <div className="border-t border-stone-200 pt-4">
                    <p className="text-xs uppercase tracking-wide text-stone-500 font-semibold mb-2">Marketplace Advisories</p>
                    <div className="space-y-2">
                        {marketplaceFlags.map((flag, i) => (
                            <div
                                key={i}
                                className="flex items-start gap-2 p-2 bg-amber-50 border border-amber-200 rounded-lg text-sm"
                            >
                                <AlertTriangle className="w-4 h-4 text-amber-600 mt-0.5 flex-shrink-0" />
                                <div>
                                    <span className="font-medium text-amber-800">{flag.marketplace}:</span>{" "}
                                    <span className="text-amber-700">{flag.message}</span>
                                </div>
                            </div>
                        ))}
                    </div>
                </div>
            )}
        </Card>
    )
}
