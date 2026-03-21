"use client"

import { useTranslation } from "react-i18next"

import { Card } from "@/components/card"
import { cn } from "@/lib/utils"
import { FileText, Tag, AlertCircle, CheckCircle2 } from "lucide-react"

interface ListingField {
    id: string
    display_name: string
    content: string | null
    source: string
    non_ai_field?: boolean
}

interface ListingPreviewCardProps {
    title: ListingField | null
    shortDescription: ListingField | null
    description: ListingField | null
    bulletPoints: ListingField[]
    tags: string[]
    materials: ListingField | null
    careInstructions: ListingField | null
    className?: string
}

export function ListingPreviewCard({
    title,
    shortDescription,
    description: _description,
    bulletPoints,
    tags,
    materials,
    careInstructions,
    className,
}: ListingPreviewCardProps) {
    const { t } = useTranslation()

    const missingFields = [
        materials?.content === null && materials,
        careInstructions?.content === null && careInstructions,
    ].filter(Boolean) as ListingField[]

    return (
        <Card className={cn("p-6 bg-gradient-to-br from-violet-50/50 to-indigo-50/30", className)}>
            <h3 className="text-xl font-serif font-bold text-[#4C1D95] mb-4 flex items-center gap-2">
                <FileText className="w-5 h-5" />
                {t("report.listing_preview.title")}
            </h3>

            {title?.content && (
                <div className="mb-4">
                    <p className="text-xs uppercase tracking-wide text-stone-500 font-semibold mb-1">{t("report.listing_preview.product_title")}</p>
                    <p className="text-lg font-semibold text-stone-800">{title.content}</p>
                </div>
            )}

            {shortDescription?.content && (
                <div className="mb-4">
                    <p className="text-xs uppercase tracking-wide text-stone-500 font-semibold mb-1">{t("report.listing_preview.tagline")}</p>
                    <p className="text-sm text-stone-600 italic">{shortDescription.content}</p>
                </div>
            )}

            {bulletPoints.length > 0 && (
                <div className="mb-4">
                    <p className="text-xs uppercase tracking-wide text-stone-500 font-semibold mb-2">{t("report.listing_preview.features")}</p>
                    <ul className="space-y-1">
                        {bulletPoints.map((bp, i) => (
                            <li key={bp.id || i} className="flex items-start gap-2 text-sm text-stone-700">
                                <CheckCircle2 className="w-4 h-4 text-violet-500 mt-0.5 flex-shrink-0" />
                                {bp.content || t("report.listing_preview.pending")}
                            </li>
                        ))}
                    </ul>
                </div>
            )}

            {tags.length > 0 && (
                <div className="mb-4">
                    <p className="text-xs uppercase tracking-wide text-stone-500 font-semibold mb-2">{t("report.listing_preview.tags")}</p>
                    <div className="flex flex-wrap gap-2">
                        {tags.map((tag, i) => (
                            <span
                                key={i}
                                className="inline-flex items-center gap-1 px-2.5 py-1 bg-violet-100 text-violet-700 rounded-full text-xs font-medium"
                            >
                                <Tag className="w-3 h-3" />
                                {tag}
                            </span>
                        ))}
                    </div>
                </div>
            )}

            {missingFields.length > 0 && (
                <div className="mt-4 p-4 bg-amber-50 border border-amber-200 rounded-lg">
                    <div className="flex items-start gap-3">
                        <AlertCircle className="w-5 h-5 text-amber-600 mt-0.5 flex-shrink-0" />
                        <div>
                            <p className="text-sm font-semibold text-amber-800 mb-1">{t("report.listing_preview.awaiting_input")}</p>
                            <p className="text-xs text-amber-700 mb-2">
                                {t("report.listing_preview.awaiting_input_desc")}
                            </p>
                            <ul className="space-y-1">
                                {missingFields.map((field) => (
                                    <li key={field.id} className="text-sm text-amber-800 flex items-center gap-2">
                                        <span className="w-1.5 h-1.5 bg-amber-500 rounded-full" />
                                        <span className="font-medium">{field.display_name}</span>
                                    </li>
                                ))}
                            </ul>
                        </div>
                    </div>
                </div>
            )}
        </Card>
    )
}
