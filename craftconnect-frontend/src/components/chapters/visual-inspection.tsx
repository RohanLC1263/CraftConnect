"use client"

import type { VisualInspectionProps, ImageCheck } from '@/types/visual-inspection';
import {
    getObservationPrefix,
    getImpactExplanation,
    transformToGentleAdvice,
    getStatusIndicator
} from '@/lib/conservator-language';
import { StateIndicator } from '@/components/state-indicator';

function ConservationNote({ check }: { check: ImageCheck }) {
    const { icon, color } = getStatusIndicator(check.status);
    const prefix = getObservationPrefix(check.status);
    const gentleAdvice = check.status !== 'pass'
        ? transformToGentleAdvice(check.fix_suggestion)
        : null;

    return (
        <div className="space-y-3 pb-editorial-generous border-b border-stone-200 last:border-0">
            {/* Observation Header */}
            <div className="flex items-start gap-3">
                <span className={`text-2xl ${color} mt-1`}>{icon}</span>
                <div className="flex-1 space-y-2">
                    <h3 className="text-lg font-serif text-deep-charcoal">
                        {check.display_name}
                    </h3>
                    <p className="text-sm text-muted-foreground font-light italic">
                        {prefix}
                    </p>
                </div>
            </div>

            {/* Rationale (Why This Matters) */}
            <div className="pl-11 space-y-2">
                <p className="text-base text-deep-charcoal leading-relaxed">
                    {check.rationale}
                </p>

                {/* Impact Explanation */}
                <p className="text-sm text-muted-foreground font-light">
                    {getImpactExplanation(check.impact_type)}
                </p>

                {/* Gentle Advisory (if needed) */}
                {gentleAdvice && (
                    <div className="mt-4 p-4 bg-canvas rounded-lg border border-stone-200">
                        <p className="text-sm text-deep-charcoal leading-relaxed">
                            {gentleAdvice}
                        </p>
                    </div>
                )}
            </div>
        </div>
    );
}

function PositiveSignals({ signals }: { signals: string[] }) {
    if (signals.length === 0) return null;

    return (
        <div className="space-y-4 pb-editorial-generous border-b border-stone-200">
            <h3 className="text-lg font-serif text-deep-charcoal">
                What's Already Strong
            </h3>
            <ul className="space-y-2 pl-11">
                {signals.map((signal, idx) => (
                    <li key={idx} className="text-base text-forest-jade leading-relaxed">
                        {signal.replace('✔ ', '')}
                    </li>
                ))}
            </ul>
        </div>
    );
}

function SuggestedViews({ recommendations }: { recommendations: string[] }) {
    if (recommendations.length === 0) return null;

    return (
        <div className="space-y-4">
            <h3 className="text-lg font-serif text-deep-charcoal">
                Suggested Next Images
            </h3>
            <p className="text-sm text-muted-foreground font-light leading-relaxed">
                These additional views would help collectors see the full story of your craft:
            </p>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pl-11">
                {recommendations.map((rec, idx) => (
                    <div
                        key={idx}
                        className="aspect-[4/3] border-2 border-dashed border-stone-300 rounded-lg flex items-center justify-center p-4 bg-white/50"
                    >
                        <p className="text-sm text-center text-muted-foreground font-light">
                            {rec}
                        </p>
                    </div>
                ))}
            </div>
        </div>
    );
}

export function VisualInspection({
    imageUrl,
    qualityData,
    className = ''
}: VisualInspectionProps) {
    return (
        <div className={`min-h-screen bg-canvas ${className}`}>
            {/* State Indicator */}
            <div className="fixed top-8 right-8 z-10">
                <StateIndicator state="WORKING_DRAFT" />
            </div>

            {/* Two-Column Layout */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-editorial-massive p-8 md:p-12">
                {/* Left Column: Sticky Framed Artwork */}
                <div className="lg:sticky lg:top-8 lg:self-start">
                    <div className="space-y-6 animate-ritual-fade">
                        {/* Chapter Title */}
                        <div className="space-y-2">
                            <h1 className="text-4xl md:text-5xl font-serif font-normal text-midnight-indigo tracking-tight">
                                The Visual Inspection
                            </h1>
                            <p className="text-lg text-muted-foreground font-light leading-relaxed">
                                Let's examine your work together.
                            </p>
                        </div>

                        {/* Framed Image */}
                        <div className="relative aspect-[4/3] border-2 border-stone-300 rounded-lg bg-white shadow-[0_2px_8px_rgba(0,0,0,0.04),0_1px_2px_rgba(0,0,0,0.02)]">
                            {/* Matting */}
                            <div className="absolute inset-6 md:inset-12 border border-stone-200 rounded-sm" />

                            {/* Image */}
                            <img
                                src={imageUrl}
                                alt="Your work"
                                className="absolute inset-0 w-full h-full object-contain p-8 md:p-16"
                            />
                        </div>

                        {/* Overall Assessment */}
                        <div className="p-6 bg-white rounded-lg border border-stone-200">
                            <p className="text-base text-deep-charcoal leading-relaxed">
                                {qualityData.summary}
                            </p>
                        </div>
                    </div>
                </div>

                {/* Right Column: Scrolling Conservation Notes */}
                <div className="space-y-editorial-massive">
                    {/* Positive Signals First */}
                    <PositiveSignals signals={qualityData.positive_signals} />

                    {/* Conservation Notes */}
                    <div className="space-y-editorial-generous">
                        <h2 className="text-2xl font-serif text-midnight-indigo">
                            Conservation Notes
                        </h2>
                        <div className="space-y-editorial-generous">
                            {qualityData.checks.map((check) => (
                                <ConservationNote key={check.id} check={check} />
                            ))}
                        </div>
                    </div>

                    {/* Suggested Next Images */}
                    <SuggestedViews recommendations={qualityData.image_role_recommendations} />
                </div>
            </div>
        </div>
    );
}
