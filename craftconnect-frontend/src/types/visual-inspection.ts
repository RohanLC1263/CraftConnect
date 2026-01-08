/**
 * Frontend types for Chapter 2: The Visual Inspection
 * Maps to backend ImageQualityAgent schema
 */

export type CheckStatus = 'pass' | 'needs_attention' | 'recommended';
export type CheckSeverity = 'blocking' | 'advisory';
export type ImpactType = 'trust' | 'visibility' | 'conversion' | 'returns';

export interface ImageCheck {
    id: string;
    display_name: string;
    status: CheckStatus;
    severity: CheckSeverity;
    rationale: string;
    impact_type: ImpactType;
    fix_suggestion: string;
    applicable_marketplaces: string[];
    decision_trace?: Record<string, any>;
}

export interface ImageQualityData {
    overall_readiness: 'ready' | 'almost_ready' | 'needs_improvement';
    summary: string;
    checks: ImageCheck[];
    image_role_recommendations: string[];
    positive_signals: string[];
    decision_trace?: Record<string, any>;
}

export interface VisualInspectionProps {
    imageUrl: string;
    qualityData: ImageQualityData;
    onReupload?: () => void;
    className?: string;
}
