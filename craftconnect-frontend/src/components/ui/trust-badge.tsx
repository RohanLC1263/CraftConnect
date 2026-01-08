"use client"

import { useState } from 'react';
import type { TrustBadge as TrustBadgeType } from '@/types/makers-mark';

interface TrustBadgeProps {
    badge: TrustBadgeType;
    index: number;
    className?: string;
}

/**
 * Trust badge displayed as a wax seal / stamp
 * Animates in gently with staggered delay
 */
export function TrustBadge({ badge, index, className = '' }: TrustBadgeProps) {
    const [isHovered, setIsHovered] = useState(false);

    // Staggered animation delay
    const animationDelay = `${index * 200}ms`;

    // Badge color based on confidence type
    const badgeStyles = {
        structural: 'bg-forest-jade/10 border-forest-jade text-forest-jade',
        declared: 'bg-turmeric/10 border-turmeric text-turmeric',
        inferred: 'bg-muted-gold/10 border-muted-gold text-muted-gold',
    }[badge.confidence_type];

    return (
        <div
            className={`
        relative
        inline-flex
        items-center
        gap-2
        px-4
        py-2
        rounded-full
        border-2
        ${badgeStyles}
        transition-all
        duration-ritual
        ${isHovered ? 'scale-105' : 'scale-100'}
        animate-ritual-fade
        ${className}
      `}
            style={{ animationDelay }}
            onMouseEnter={() => setIsHovered(true)}
            onMouseLeave={() => setIsHovered(false)}
            title={badge.description}
        >
            {/* Seal Icon */}
            <div className="w-6 h-6 rounded-full border-2 border-current flex items-center justify-center">
                <span className="text-xs font-serif">✓</span>
            </div>

            {/* Label */}
            <span className="text-sm font-medium">
                {badge.label}
            </span>

            {/* Tooltip on Hover */}
            {isHovered && (
                <div className="absolute top-full left-1/2 -translate-x-1/2 mt-2 w-64 p-3 bg-white border border-stone-200 rounded-lg shadow-lg z-10 animate-ritual-fade">
                    <p className="text-xs text-deep-charcoal leading-relaxed">
                        {badge.description}
                    </p>
                    <div className="mt-2 text-xs text-muted-foreground italic">
                        Source: {badge.confidence_type}
                    </div>
                </div>
            )}
        </div>
    );
}
