/**
 * Language Transformation: Technical → Conservator Voice
 * 
 * Converts ImageQualityAgent output to warm, observational language
 * that feels like a thoughtful colleague, not a judge.
 */

import type { CheckStatus, ImpactType } from '@/types/visual-inspection';

/**
 * Transform status to observational language
 */
export function getObservationPrefix(status: CheckStatus): string {
    switch (status) {
        case 'pass':
            return "Here's what I notice:";
        case 'needs_attention':
            return "Something to consider:";
        case 'recommended':
            return "Worth thinking about:";
    }
}

/**
 * Transform impact type to collector-facing language
 */
export function getImpactExplanation(impactType: ImpactType): string {
    switch (impactType) {
        case 'trust':
            return "This helps collectors feel confident in the quality.";
        case 'visibility':
            return "This affects how easily buyers can find your work.";
        case 'conversion':
            return "This influences whether browsers become buyers.";
        case 'returns':
            return "This helps set accurate expectations, reducing returns.";
    }
}

/**
 * Transform fix suggestion to gentle advisory
 */
export function transformToGentleAdvice(fixSuggestion: string): string {
    // Remove imperative language
    let gentle = fixSuggestion
        .replace(/^Upload /, 'You might upload ')
        .replace(/^Add /, 'Consider adding ')
        .replace(/^Ensure /, 'It would help to ensure ')
        .replace(/^Try /, 'You could try ')
        .replace(/\.$/, '');

    // Add softening phrase
    return `${gentle} if you plan to reshoot.`;
}

/**
 * Get visual indicator for status (not red/green, warm/neutral)
 */
export function getStatusIndicator(status: CheckStatus): {
    icon: string;
    color: string;
} {
    switch (status) {
        case 'pass':
            return { icon: '✓', color: 'text-forest-jade' };
        case 'needs_attention':
            return { icon: '○', color: 'text-turmeric' };
        case 'recommended':
            return { icon: '◇', color: 'text-muted-foreground' };
    }
}
