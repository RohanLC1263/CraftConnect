"use client"

import { useState } from 'react';
import type { CuratorsSealProps, ReadinessCheckItem } from '@/types/curators-seal';
import { StateIndicator } from '@/components/state-indicator';

/**
 * Transform checklist status to declarative statement
 */
function getDeclarativeStatement(item: ReadinessCheckItem): string {
    switch (item.status) {
        case 'complete':
            return `Documented as ${item.display_name.toLowerCase()} meeting professional standards.`;
        case 'partial':
            return `${item.display_name} partially documented. ${item.how_to_fix}`;
        case 'needs_input':
            return `${item.display_name} requires artisan input. ${item.how_to_fix}`;
    }
}

function DocumentationSection({ item }: { item: ReadinessCheckItem }) {
    const isComplete = item.status === 'complete';

    return (
        <div className="space-y-2 pb-6 border-b border-stone-300 last:border-0">
            {/* Section Title */}
            <h4 className="text-lg font-serif font-medium text-midnight-indigo">
                {item.display_name}
            </h4>

            {/* Declarative Statement */}
            <p className="text-base text-deep-charcoal leading-relaxed">
                {getDeclarativeStatement(item)}
            </p>

            {/* Rationale */}
            <p className="text-sm text-muted-foreground font-light leading-relaxed">
                {item.rationale}
            </p>

            {/* Status Indicator */}
            <div className="flex items-center gap-2 text-sm">
                {isComplete ? (
                    <span className="text-forest-jade font-medium">✓ Complete</span>
                ) : (
                    <span className="text-turmeric font-medium">○ Attention Required</span>
                )}
            </div>
        </div>
    );
}

function SealButton({ onSeal, isSealed }: { onSeal?: () => void; isSealed?: boolean }) {
    const [isSealing, setIsSealing] = useState(false);

    const handleSeal = () => {
        setIsSealing(true);
        setTimeout(() => {
            onSeal?.();
        }, 2000); // Match seal animation duration
    };

    if (isSealed) {
        return (
            <div className="text-center space-y-4">
                <div className="inline-flex items-center gap-3 px-8 py-4 bg-forest-jade/10 border-2 border-forest-jade rounded-lg">
                    <div className="w-12 h-12 rounded-full bg-forest-jade flex items-center justify-center">
                        <span className="text-2xl text-white">✓</span>
                    </div>
                    <span className="text-lg font-serif font-semibold text-forest-jade">
                        Sealed & Prepared
                    </span>
                </div>
            </div>
        );
    }

    return (
        <div className="text-center space-y-4">
            <button
                onClick={handleSeal}
                disabled={isSealing}
                className={`
          px-12 py-4
          bg-terracotta
          text-white
          font-serif font-semibold text-lg
          rounded-lg
          border-2 border-terracotta-dark
          shadow-lg
          hover:bg-terracotta-dark
          transition-all
          disabled:opacity-50
          disabled:cursor-not-allowed
          ${isSealing ? 'animate-seal-descend' : ''}
        `}
            >
                {isSealing ? 'Sealing...' : 'Seal & Prepare for Exhibition'}
            </button>
            <p className="text-sm text-muted-foreground font-light italic">
                This action will finalize your catalog entry.
            </p>
        </div>
    );
}

export function CuratorsSeal({
    readinessData,
    onSeal,
    onCreateVersion,
    isSealed = false,
    catalogEntryId,
    sealedTimestamp,
    className = ''
}: CuratorsSealProps) {
    const currentState = isSealed ? 'CURATED_CATALOG' : 'REVIEWED_DRAFT';

    return (
        <div className={`min-h-screen ${isSealed ? 'bg-white' : 'bg-white'} ${className}`}>
            {/* State Indicator */}
            <div className="fixed top-8 right-8 z-10">
                <StateIndicator state={currentState} />
            </div>

            {/* Single-Column Centered Formal Layout */}
            <div className="max-w-3xl mx-auto p-8 md:p-12 space-y-editorial-tight">
                {/* Catalog Entry Header (if sealed) */}
                {isSealed && catalogEntryId && (
                    <div className="text-center pb-editorial-tight border-b-2 border-midnight-indigo">
                        <p className="text-sm uppercase tracking-wider text-muted-foreground mb-2">
                            Catalog Entry
                        </p>
                        <p className="text-2xl font-serif font-bold text-midnight-indigo">
                            #{catalogEntryId}
                        </p>
                        {sealedTimestamp && (
                            <p className="text-sm text-muted-foreground mt-2">
                                Cataloged on {new Date(sealedTimestamp).toLocaleDateString('en-US', {
                                    year: 'numeric',
                                    month: 'long',
                                    day: 'numeric'
                                })}
                            </p>
                        )}
                    </div>
                )}

                {/* Chapter Title */}
                <div className="text-center space-y-4 animate-ritual-fade">
                    <h1 className="text-5xl md:text-6xl font-serif font-semibold text-midnight-indigo tracking-tight">
                        {isSealed ? 'Prepared for Exhibition' : 'The Curator\'s Seal'}
                    </h1>
                    <p className="text-lg text-muted-foreground font-light leading-relaxed max-w-2xl mx-auto">
                        {isSealed
                            ? 'This entry has been formally documented and prepared for public exhibition.'
                            : 'Final documentation review before public exhibition.'}
                    </p>
                </div>

                {/* Readiness Summary */}
                <div className="p-8 bg-canvas/30 border-2 border-stone-300 rounded-lg text-center">
                    <p className="text-xl font-serif text-deep-charcoal">
                        {readinessData.readiness_description}
                    </p>
                </div>

                {/* Positive Signals */}
                {readinessData.positive_signals.length > 0 && (
                    <div className="space-y-4">
                        <h2 className="text-2xl font-serif font-semibold text-midnight-indigo text-center">
                            Documentation Strengths
                        </h2>
                        <ul className="space-y-2">
                            {readinessData.positive_signals.map((signal, idx) => (
                                <li key={idx} className="text-base text-forest-jade leading-relaxed flex items-start gap-2">
                                    <span className="mt-1">✓</span>
                                    <span>{signal.replace('[+] ', '').replace('Craft identity verified for general marketplace listing', 'Craft identity verified and documented.')}</span>
                                </li>
                            ))}
                        </ul>
                    </div>
                )}

                {/* Condition & Documentation Record */}
                <div className="space-y-editorial-tight">
                    <h2 className="text-2xl font-serif font-semibold text-midnight-indigo text-center pb-4 border-b-2 border-midnight-indigo">
                        Condition & Documentation Record
                    </h2>
                    <div className="space-y-editorial-tight">
                        {readinessData.checklist.map((item) => (
                            <DocumentationSection key={item.id} item={item} />
                        ))}
                    </div>
                </div>

                {/* Marketplace Considerations */}
                {readinessData.eligibility_summary.reasoning.length > 0 && (
                    <div className="space-y-4 p-6 bg-canvas/30 border border-stone-300 rounded-lg">
                        <h3 className="text-lg font-serif font-semibold text-midnight-indigo">
                            Marketplace Considerations
                        </h3>
                        <ul className="space-y-2">
                            {readinessData.eligibility_summary.reasoning.map((reason, idx) => (
                                <li key={idx} className="text-sm text-deep-charcoal leading-relaxed">
                                    {reason}
                                </li>
                            ))}
                        </ul>
                    </div>
                )}

                {/* Seal Action */}
                {!isSealed && (
                    <div className="pt-editorial-tight border-t-2 border-stone-300">
                        <SealButton onSeal={onSeal} isSealed={isSealed} />
                    </div>
                )}

                {/* Sealed State Actions */}
                {isSealed && (
                    <div className="pt-editorial-tight border-t-2 border-stone-300 text-center space-y-4">
                        <div className="inline-flex items-center gap-3 px-8 py-4 bg-forest-jade/10 border-2 border-forest-jade rounded-lg">
                            <div className="w-12 h-12 rounded-full bg-forest-jade flex items-center justify-center">
                                <span className="text-2xl text-white">✓</span>
                            </div>
                            <span className="text-lg font-serif font-semibold text-forest-jade">
                                Sealed & Prepared
                            </span>
                        </div>
                        {onCreateVersion && (
                            <div className="pt-4">
                                <button
                                    onClick={onCreateVersion}
                                    className="text-sm text-terracotta underline hover:text-terracotta-dark transition-colors"
                                >
                                    Create New Version
                                </button>
                            </div>
                        )}
                    </div>
                )}

                {/* Assumptions & Limits */}
                <div className="pt-editorial-tight border-t border-stone-200">
                    <details className="text-xs text-muted-foreground">
                        <summary className="cursor-pointer font-medium">
                            Assessment Assumptions & Limitations
                        </summary>
                        <ul className="mt-2 space-y-1 pl-4">
                            {readinessData.assumptions_and_limits.map((limit, idx) => (
                                <li key={idx} className="leading-relaxed">• {limit}</li>
                            ))}
                        </ul>
                    </details>
                </div>
            </div>
        </div>
    );
}
