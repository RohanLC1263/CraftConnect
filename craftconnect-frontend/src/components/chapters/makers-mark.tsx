"use client"

import type { MakersMarkProps, MarketplaceFlag, ProfileSection } from '@/types/makers-mark';
import { StateIndicator } from '@/components/state-indicator';
import { ConversationalInput } from '@/components/ui/conversational-input';
import { TrustBadge } from '@/components/ui/trust-badge';

function BiographySection({ section, onInputChange }: {
    section: ProfileSection;
    onInputChange?: (value: string) => void;
}) {
    const isUserRequired = section.source === 'user_required';
    const hasContent = Boolean(section.content);

    return (
        <div className="space-y-4">
            {/* Section Title */}
            <h3 className="text-xl font-serif text-midnight-indigo">
                {section.title}
            </h3>

            {/* Rationale (Why This Matters) */}
            <p className="text-sm text-muted-foreground font-light italic leading-relaxed">
                {section.rationale}
            </p>

            {/* Content or Input */}
            <div className="text-lg text-deep-charcoal leading-relaxed">
                {isUserRequired && !hasContent ? (
                    // Conversational Input
                    <p className="font-light">
                        {section.id === 'artisan_identity' && (
                            <>
                                This piece was crafted by{' '}
                                <ConversationalInput
                                    placeholder="your name or cooperative"
                                    onBlur={onInputChange}
                                    required={section.non_ai_field}
                                />
                                .
                            </>
                        )}
                        {section.id === 'certifications' && (
                            <>
                                Would you like to share any certifications or awards?{' '}
                                <ConversationalInput
                                    placeholder="optional"
                                    onBlur={onInputChange}
                                />
                            </>
                        )}
                    </p>
                ) : hasContent ? (
                    // Display Content
                    <p className="font-light">{section.content}</p>
                ) : (
                    // Derived but Empty
                    <p className="text-muted-foreground font-light italic">
                        Information will appear here once we know more about your craft.
                    </p>
                )}
            </div>

            {/* Non-AI Field Marker */}
            {section.non_ai_field && (
                <div className="flex items-center gap-2 text-xs text-muted-foreground">
                    <span className="w-2 h-2 rounded-full bg-terracotta/40" />
                    <span>Your voice, your story</span>
                </div>
            )}
        </div>
    );
}

function PositiveSignals({ signals }: { signals: string[] }) {
    if (signals.length === 0) return null;

    return (
        <div className="space-y-4 p-6 bg-canvas/50 rounded-lg border border-stone-200">
            <h3 className="text-lg font-serif text-deep-charcoal">
                What Collectors Will Appreciate
            </h3>
            <ul className="space-y-2">
                {signals.map((signal, idx) => (
                    <li key={idx} className="text-base text-forest-jade leading-relaxed flex items-start gap-2">
                        <span className="mt-1">✓</span>
                        <span>{signal.replace('✔ ', '')}</span>
                    </li>
                ))}
            </ul>
        </div>
    );
}

function MarketplaceAdvisories({ flags }: { flags: MarketplaceFlag[] }) {
    if (flags.length === 0) return null;

    return (
        <div className="space-y-4">
            <h3 className="text-lg font-serif text-midnight-indigo">
                Marketplace Considerations
            </h3>
            {flags.map((flag, idx) => (
                <div key={idx} className="p-4 bg-white rounded-lg border border-stone-200">
                    <p className="text-sm text-deep-charcoal leading-relaxed">
                        {flag.message}
                    </p>
                    <p className="mt-2 text-xs text-muted-foreground">
                        Relevant for: {flag.marketplace}
                    </p>
                </div>
            ))}
        </div>
    );
}

export function MakersMark({
    trustData,
    onInputChange,
    className = ''
}: MakersMarkProps) {
    const handleSectionInput = (sectionId: string) => (value: string) => {
        onInputChange?.(sectionId, value);
    };

    // Determine if we're transitioning to REVIEWED_DRAFT
    // (when artisan has provided some input)
    const hasAnyInput = trustData.profile_sections.some(s => s.content);
    const currentState = hasAnyInput ? 'REVIEWED_DRAFT' : 'WORKING_DRAFT';
    const spacingClass = hasAnyInput ? 'space-y-editorial-generous' : 'space-y-editorial-massive';

    return (
        <div className={`min-h-screen bg-canvas ${className}`}>
            {/* State Indicator */}
            <div className="fixed top-8 right-8 z-10">
                <StateIndicator state={currentState} />
            </div>

            {/* Single-Column Narrative Flow */}
            <div className={"max-w-3xl mx-auto p-8 md:p-12 space-y-editorial-massive"}>
                {/* Chapter Title */}
                <div className="space-y-4 animate-ritual-fade">
                    <h1 className="text-4xl md:text-5xl font-serif font-normal text-midnight-indigo tracking-tight">
                        The Maker's Mark
                    </h1>
                    <p className="text-lg text-muted-foreground font-light leading-relaxed">
                        Every craft carries a story. Let's document yours.
                    </p>
                </div>

                {/* Trust Description */}
                <div className="p-6 bg-white rounded-lg border border-stone-200">
                    <p className="text-base text-deep-charcoal leading-relaxed">
                        {trustData.trust_description}
                    </p>
                </div>

                {/* Positive Signals */}
                <PositiveSignals signals={trustData.positive_signals} />

                {/* Biography Sections */}
                <div className={spacingClass}>
                    <h2 className="text-2xl font-serif text-midnight-indigo">
                        Your Biography
                    </h2>
                    <div className={spacingClass}>
                        {trustData.profile_sections.map((section) => (
                            <BiographySection
                                key={section.id}
                                section={section}
                                onInputChange={handleSectionInput(section.id)}
                            />
                        ))}
                    </div>
                </div>

                {/* Trust Badges */}
                {trustData.trust_badges.length > 0 && (
                    <div className="space-y-6">
                        <h2 className="text-2xl font-serif text-midnight-indigo">
                            Heritage Markers
                        </h2>
                        <p className="text-sm text-muted-foreground font-light leading-relaxed">
                            These markers help collectors understand the authenticity and provenance of your work.
                        </p>
                        <div className="flex flex-wrap gap-4">
                            {trustData.trust_badges.map((badge, idx) => (
                                <TrustBadge key={badge.id} badge={badge} index={idx} />
                            ))}
                        </div>
                    </div>
                )}

                {/* Marketplace Advisories */}
                <MarketplaceAdvisories flags={trustData.marketplace_flags} />

                {/* Gentle Encouragement */}
                <div className="pt-editorial-generous border-t border-stone-200">
                    <p className="text-sm text-muted-foreground font-light italic text-center">
                        Your perspective matters. Collectors connect with people, not just products.
                    </p>
                </div>
            </div>
        </div>
    );
}
