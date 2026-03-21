import { useState } from "react"
import { useTranslation } from "react-i18next"
import {
    Globe,
    ShoppingBag,
    Smartphone,
    FileText,
    CheckCircle2,
    ChevronDown,
    ChevronUp,
    ExternalLink,
    Copy,
    Check
} from "lucide-react"
import { Card } from "@/components/ui/card"
import { Button } from "@/components/button"
import { cn } from "@/lib/utils"

interface DigitalizationGuideProps {
    storyText?: string
    listingTitle?: string
    socialCaption?: string
}

export function DigitalizationGuide({ storyText, listingTitle, socialCaption }: DigitalizationGuideProps) {
    const { t } = useTranslation()
    const [expandedStep, setExpandedStep] = useState<number | null>(null)
    const [copiedItem, setCopiedItem] = useState<string | null>(null)

    const handleCopy = (text: string, itemId: string) => {
        navigator.clipboard.writeText(text)
        setCopiedItem(itemId)
        setTimeout(() => setCopiedItem(null), 2000)
    }

    const channels = [
        {
            id: "website",
            icon: Globe,
            title: t("report.roadmap.c1.title"),
            subtitle: t("report.roadmap.c1.subtitle"),
            difficultyId: "Beginner",
            difficultyLabel: t("report.roadmap.c1.difficulty"),
            timeEstimate: t("report.roadmap.c1.time"),
            steps: [
                t("report.roadmap.c1.s1"),
                t("report.roadmap.c1.s2"),
                t("report.roadmap.c1.s3"),
                t("report.roadmap.c1.s4"),
                t("report.roadmap.c1.s5")
            ],
            copyableContent: storyText || t("report.roadmap.c1.placeholder"),
            copyLabel: t("report.roadmap.c1.copy_label"),
            externalLinks: [
                { label: t("report.roadmap.c1.l1"), url: "https://sites.google.com" },
                { label: t("report.roadmap.c1.l2"), url: "https://www.wix.com" }
            ]
        },
        {
            id: "amazon",
            icon: ShoppingBag,
            title: t("report.roadmap.c2.title"),
            subtitle: t("report.roadmap.c2.subtitle"),
            difficultyId: "Intermediate",
            difficultyLabel: t("report.roadmap.c2.difficulty"),
            timeEstimate: t("report.roadmap.c2.time"),
            steps: [
                t("report.roadmap.c2.s1"),
                t("report.roadmap.c2.s2"),
                t("report.roadmap.c2.s3"),
                t("report.roadmap.c2.s4"),
                t("report.roadmap.c2.s5"),
                t("report.roadmap.c2.s6")
            ],
            copyableContent: listingTitle || t("report.roadmap.c2.placeholder"),
            copyLabel: t("report.roadmap.c2.copy_label"),
            externalLinks: [
                { label: t("report.roadmap.c2.l1"), url: "https://www.amazon.in/karigar" },
                { label: t("report.roadmap.c2.l2"), url: "https://seller.flipkart.com/samarth" }
            ]
        },
        {
            id: "social",
            icon: Smartphone,
            title: t("report.roadmap.c3.title"),
            subtitle: t("report.roadmap.c3.subtitle"),
            difficultyId: "Beginner",
            difficultyLabel: t("report.roadmap.c3.difficulty"),
            timeEstimate: t("report.roadmap.c3.time"),
            steps: [
                t("report.roadmap.c3.s1"),
                t("report.roadmap.c3.s2"),
                t("report.roadmap.c3.s3"),
                t("report.roadmap.c3.s4"),
                t("report.roadmap.c3.s5"),
                t("report.roadmap.c3.s6")
            ],
            copyableContent: socialCaption || t("report.roadmap.c3.placeholder"),
            copyLabel: t("report.roadmap.c3.copy_label"),
            externalLinks: [
                { label: t("report.roadmap.c3.l1"), url: "https://business.instagram.com" },
                { label: t("report.roadmap.c3.l2"), url: "https://business.whatsapp.com" }
            ]
        },
        {
            id: "govt",
            icon: FileText,
            title: t("report.roadmap.c4.title"),
            subtitle: t("report.roadmap.c4.subtitle"),
            difficultyId: "Advanced",
            difficultyLabel: t("report.roadmap.c4.difficulty"),
            timeEstimate: t("report.roadmap.c4.time"),
            steps: [
                t("report.roadmap.c4.s1"),
                t("report.roadmap.c4.s2"),
                t("report.roadmap.c4.s3"),
                t("report.roadmap.c4.s4"),
                t("report.roadmap.c4.s5")
            ],
            copyableContent: "",
            copyLabel: "",
            externalLinks: [
                { label: t("report.roadmap.c4.l1"), url: "https://ipindia.gov.in/gi.htm" },
                { label: t("report.roadmap.c4.l2"), url: "https://gem.gov.in" },
                { label: t("report.roadmap.c4.l3"), url: "https://www.mudra.org.in" }
            ]
        }
    ]

    const difficultyColors: Record<string, string> = {
        "Beginner": "bg-emerald-100 text-emerald-700",
        "Intermediate": "bg-amber-100 text-amber-700",
        "Advanced": "bg-red-100 text-red-700"
    }

    return (
        <section className="space-y-6 pt-8 border-t border-stone-200">
            <div className="flex items-center justify-between">
                <div>
                    <h3 className="text-2xl font-serif font-bold text-[#8B4513]">
                        {t("report.roadmap.title")}
                    </h3>
                    <p className="text-stone-500 text-sm mt-1">
                        {t("report.roadmap.subtitle")}
                    </p>
                </div>
                <span className="text-sm bg-emerald-50 text-emerald-700 border border-emerald-100 px-3 py-1 rounded-full">
                    {t("report.roadmap.channels_count")}
                </span>
            </div>

            <div className="space-y-4">
                {channels.map((channel, idx) => (
                    <Card
                        key={channel.id}
                        className={cn(
                            "border-stone-200 overflow-hidden transition-all",
                            expandedStep === idx && "ring-2 ring-[#D2691E]/30"
                        )}
                    >
                        <button
                            onClick={() => setExpandedStep(expandedStep === idx ? null : idx)}
                            className="w-full p-4 flex items-center justify-between hover:bg-stone-50 transition-colors"
                        >
                            <div className="flex items-center gap-4">
                                <div className="w-10 h-10 rounded-full bg-[#D2691E]/10 flex items-center justify-center text-[#D2691E]">
                                    <channel.icon className="w-5 h-5" />
                                </div>
                                <div className="text-left">
                                    <h4 className="font-semibold text-stone-800">{channel.title}</h4>
                                    <p className="text-xs text-stone-500">{channel.subtitle}</p>
                                </div>
                            </div>
                            <div className="flex items-center gap-3">
                                <span className={cn("text-xs px-2 py-0.5 rounded-full", difficultyColors[channel.difficultyId])}>
                                    {channel.difficultyLabel}
                                </span>
                                <span className="text-xs text-stone-400">{channel.timeEstimate}</span>
                                {expandedStep === idx ? (
                                    <ChevronUp className="w-5 h-5 text-stone-400" />
                                ) : (
                                    <ChevronDown className="w-5 h-5 text-stone-400" />
                                )}
                            </div>
                        </button>

                        {expandedStep === idx && (
                            <div className="px-4 pb-4 pt-2 border-t border-stone-100 bg-stone-50/50">
                                <ol className="space-y-2 mb-4">
                                    {channel.steps.map((step, stepIdx) => (
                                        <li key={stepIdx} className="flex items-start gap-2 text-sm text-stone-600">
                                            <CheckCircle2 className="w-4 h-4 text-emerald-500 mt-0.5 flex-shrink-0" />
                                            <span>{step}</span>
                                        </li>
                                    ))}
                                </ol>

                                {channel.copyableContent && (
                                    <div className="bg-white border border-stone-200 rounded-lg p-3 mb-4">
                                        <div className="flex items-center justify-between mb-2">
                                            <span className="text-xs font-medium text-stone-500">{channel.copyLabel}</span>
                                            <Button
                                                variant="outline"
                                                className="h-6 text-xs"
                                                onClick={() => handleCopy(channel.copyableContent, channel.id)}
                                            >
                                                {copiedItem === channel.id ? (
                                                    <><Check className="w-3 h-3 mr-1" /> {t("report.copied")}</>
                                                ) : (
                                                    <><Copy className="w-3 h-3 mr-1" /> {t("report.copy")}</>
                                                )}
                                            </Button>
                                        </div>
                                        <p className="text-xs text-stone-600 line-clamp-2">
                                            {typeof channel.copyableContent === "string"
                                                ? channel.copyableContent
                                                : (channel.copyableContent as any)?.content || ""}
                                        </p>
                                    </div>
                                )}

                                <div className="flex flex-wrap gap-2">
                                    {channel.externalLinks.map((link) => (
                                        <a
                                            key={link.url}
                                            href={link.url}
                                            target="_blank"
                                            rel="noopener noreferrer"
                                            className="inline-flex items-center gap-1 text-xs text-[#D2691E] hover:underline"
                                        >
                                            <ExternalLink className="w-3 h-3" />
                                            {link.label}
                                        </a>
                                    ))}
                                </div>
                            </div>
                        )}
                    </Card>
                ))}
            </div>
        </section>
    )
}
