/**
 * Frontend types for Chapter 5: The Curator's Seal
 * Maps to backend MarketplaceReadinessAgent schema
 */

export type ReadinessLevel = 'LOW' | 'MEDIUM' | 'HIGH';
export type CheckStatus = 'needs_input' | 'partial' | 'complete';
export type CheckSeverity = 'blocking' | 'advisory';

export interface ReadinessCheckItem {
    id: string;
    item: string;
    display_name: string;
    status: CheckStatus;
    severity: CheckSeverity;
    rationale: string;
    why_it_matters: string;
    impact_type: string;
    how_to_fix: string;
    applicable_marketplaces: string[];
    non_ai_field: boolean;
}

export interface ReadinessData {
    eligibility_summary: {
        status: string;
        reasoning: string[];
    };
    readiness_level: ReadinessLevel;
    readiness_description: string;
    checklist: ReadinessCheckItem[];
    suggested_next_steps: string[];
    positive_signals: string[];
    metadata_mapping?: Record<string, any>;
    decision_trace?: Record<string, any>;
    assumptions_and_limits: string[];
    agent_version: string;
}

export interface CuratorsSealProps {
    readinessData: ReadinessData;
    onSeal?: () => void | Promise<void>;
    onCreateVersion?: () => void | Promise<void>;
    isSealed?: boolean;
    catalogEntryId?: string;
    sealedTimestamp?: string;
    className?: string;
}
