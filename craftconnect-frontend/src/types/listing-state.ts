/**
 * CraftConnect Listing States
 * 
 * The three explicit states that govern the Studio → Catalog transformation:
 * - WORKING_DRAFT: Studio Notebook (warm, editable, encouraging)
 * - REVIEWED_DRAFT: Curator's Table (balanced, refining)
 * - CURATED_CATALOG: Living Museum Entry (formal, archival, read-only)
 */

export type ListingState =
    | 'WORKING_DRAFT'
    | 'REVIEWED_DRAFT'
    | 'CURATED_CATALOG';

export interface ListingStateConfig {
    state: ListingState;
    isEditable: boolean;
    typographyWeight: 'light' | 'medium' | 'bold';
    spacingDensity: 'massive' | 'generous' | 'tight';
    backgroundColor: 'canvas' | 'white' | 'pure-white';
    borderStyle: 'dotted' | 'solid-thin' | 'solid-thick';
}

/**
 * State configuration mapping
 */
export const LISTING_STATE_CONFIGS: Record<ListingState, ListingStateConfig> = {
    WORKING_DRAFT: {
        state: 'WORKING_DRAFT',
        isEditable: true,
        typographyWeight: 'light',
        spacingDensity: 'massive',
        backgroundColor: 'canvas',
        borderStyle: 'dotted',
    },
    REVIEWED_DRAFT: {
        state: 'REVIEWED_DRAFT',
        isEditable: true,
        typographyWeight: 'medium',
        spacingDensity: 'generous',
        backgroundColor: 'white',
        borderStyle: 'solid-thin',
    },
    CURATED_CATALOG: {
        state: 'CURATED_CATALOG',
        isEditable: false,
        typographyWeight: 'bold',
        spacingDensity: 'tight',
        backgroundColor: 'pure-white',
        borderStyle: 'solid-thick',
    },
};

/**
 * Get Tailwind classes for a given listing state
 */
export function getStateClasses(state: ListingState): string {
    const config = LISTING_STATE_CONFIGS[state];

    const bgClass = {
        'canvas': 'bg-canvas',
        'white': 'bg-white',
        'pure-white': 'bg-white',
    }[config.backgroundColor];

    const spacingClass = {
        'massive': 'gap-editorial-massive',
        'generous': 'gap-editorial-generous',
        'tight': 'gap-editorial-tight',
    }[config.spacingDensity];

    const fontWeightClass = {
        'light': 'font-light',
        'medium': 'font-normal',
        'bold': 'font-semibold',
    }[config.typographyWeight];

    return `${bgClass} ${spacingClass} ${fontWeightClass}`;
}

/**
 * Visual state indicator component props
 */
export interface StateIndicatorProps {
    state: ListingState;
    className?: string;
}
