/**
 * Frontend types for Chapter 3: The Maker's Mark
 * Maps to backend ArtisanTrustProfileAgent schema
 */

export type TrustLevel = 'LOW' | 'MEDIUM' | 'STRONG';
export type ConfidenceType = 'structural' | 'declared' | 'inferred';
export type SectionSource = 'user_required' | 'derived' | 'static';

export interface TrustBadge {
    id: string;
    label: string;
    description: string;
    confidence_type: ConfidenceType;
}

export interface ProfileSection {
    id: string;
    title: string;
    content: string | null;
    source: SectionSource;
    rationale: string;
    non_ai_field: boolean;
}

export interface MarketplaceFlag {
    marketplace: string;
    flag_type: string;
    message: string;
    severity: 'info' | 'advisory';
}

export interface ArtisanTrustData {
    trust_level: TrustLevel;
    trust_description: string;
    trust_badges: TrustBadge[];
    profile_sections: ProfileSection[];
    marketplace_flags: MarketplaceFlag[];
    positive_signals: string[];
    decision_trace?: Record<string, any>;
}

export interface MakersMarkProps {
    trustData: ArtisanTrustData;
    onInputChange?: (sectionId: string, value: string) => void;
    className?: string;
}
