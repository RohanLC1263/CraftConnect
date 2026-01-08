/**
 * Frontend types for Chapter 4: The Working Draft
 * Maps to backend ListingContentAssistant schema
 */

export type FieldSource = 'ai_generated' | 'user_required' | 'static_example';

export interface ListingField {
    id: string;
    display_name: string;
    content: string | null;
    source: FieldSource;
    editable: boolean;
    rationale: string;
    non_ai_field: boolean;
}

export interface ListingDraftData {
    title: ListingField;
    description: ListingField;
    bullet_points: ListingField[];
    materials: ListingField;
    care_instructions: ListingField;
    artisan_attribution: ListingField;
    marketplace_hints?: Record<string, any>;
    decision_trace?: Record<string, any>;
}

export interface WorkingDraftProps {
    imageUrl: string;
    draftData: ListingDraftData;
    onFieldEdit?: (fieldId: string, newContent: string) => void;
    className?: string;
}
