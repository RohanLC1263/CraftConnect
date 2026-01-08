import type { StateIndicatorProps } from '@/types/listing-state';
import { LISTING_STATE_CONFIGS } from '@/types/listing-state';

const STATE_LABELS = {
    WORKING_DRAFT: 'Studio Notebook',
    REVIEWED_DRAFT: "Curator's Table",
    CURATED_CATALOG: 'Museum Catalog',
} as const;

const STATE_DESCRIPTIONS = {
    WORKING_DRAFT: 'Drafting and refining',
    REVIEWED_DRAFT: 'Under review',
    CURATED_CATALOG: 'Archived for exhibition',
} as const;

export function StateIndicator({ state, className = '' }: StateIndicatorProps) {
    const config = LISTING_STATE_CONFIGS[state];

    // Visual styling based on state
    const stateStyles = {
        WORKING_DRAFT: 'bg-canvas border-terracotta/20 text-deep-charcoal',
        REVIEWED_DRAFT: 'bg-white border-midnight-indigo/30 text-midnight-indigo',
        CURATED_CATALOG: 'bg-white border-midnight-indigo text-midnight-indigo',
    }[state];

    const borderWidth = {
        'dotted': 'border border-dashed',
        'solid-thin': 'border',
        'solid-thick': 'border-2',
    }[config.borderStyle];

    return (
        <div className={`inline-flex items-center gap-3 px-4 py-2 rounded-lg ${borderWidth} ${stateStyles} ${className}`}>
            <div className="flex flex-col">
                <span className="text-xs uppercase tracking-wider opacity-60">
                    {STATE_DESCRIPTIONS[state]}
                </span>
                <span className={`text-sm font-serif ${config.typographyWeight === 'bold' ? 'font-semibold' : 'font-normal'}`}>
                    {STATE_LABELS[state]}
                </span>
            </div>
        </div>
    );
}
