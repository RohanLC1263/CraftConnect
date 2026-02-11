"use client"

import { useEffect, useState } from 'react';
import type { ListingField } from '@/types/working-draft';
import { Pencil } from 'lucide-react';

interface EditableFieldProps {
    field: ListingField;
    onEdit?: (newContent: string) => void;
    className?: string;
}

/**
 * Editable field with visual distinction between AI and artisan content
 * AI text appears on cream background, artisan-edited text loses background
 */
export function EditableField({ field, onEdit, className = '' }: EditableFieldProps) {
    const [isEditing, setIsEditing] = useState(false);
    const [isHovered, setIsHovered] = useState(false);
    const [localContent, setLocalContent] = useState(field.content || '');
    const [hasBeenEdited, setHasBeenEdited] = useState(false);

    useEffect(() => {
        if (!isEditing) {
            setLocalContent(field.content || '');
        }
        setHasBeenEdited(false);
    }, [field.id, field.content, isEditing]);

    const isAIGenerated = field.source === 'ai_generated' || field.source === 'static_example';
    const isUserRequired = field.source === 'user_required';
    const isEmpty = !field.content;

    const handleSave = () => {
        setIsEditing(false);
        setHasBeenEdited(true);
        onEdit?.(localContent);
    };

    const handleCancel = () => {
        setIsEditing(false);
        setLocalContent(field.content || '');
    };

    // Background color logic
    const getBackgroundClass = () => {
        if (isUserRequired) return 'bg-canvas'; // Non-AI fields always cream
        if (isAIGenerated && !hasBeenEdited) return 'bg-mist-grey/50'; // AI text on soft cream
        return 'bg-transparent'; // Artisan-edited text loses background
    };

    return (
        <div
            className={`relative group ${className}`}
            onMouseEnter={() => setIsHovered(true)}
            onMouseLeave={() => setIsHovered(false)}
        >
            {/* Field Label */}
            <div className="flex items-center justify-between mb-2">
                <h4 className="text-sm font-medium text-midnight-indigo">
                    {field.display_name}
                </h4>
                {field.non_ai_field && (
                    <span className="text-xs text-terracotta flex items-center gap-1">
                        <span className="w-2 h-2 rounded-full bg-terracotta/40" />
                        Your knowledge
                    </span>
                )}
            </div>

            {/* Rationale */}
            <p className="text-xs text-muted-foreground font-light italic mb-3 leading-relaxed">
                {field.rationale}
            </p>

            {/* Content Area */}
            <div className={`
        relative
        p-4
        rounded-lg
        border
        ${isEmpty ? 'border-dashed border-stone-300' : 'border-stone-200'}
        ${getBackgroundClass()}
        transition-all
        duration-ritual
      `}>
                {isEditing ? (
                    // Edit Mode
                    <div className="space-y-3">
                        <textarea
                            value={localContent}
                            onChange={(e) => setLocalContent(e.target.value)}
                            className="w-full min-h-[100px] p-2 bg-white border border-stone-300 rounded text-deep-charcoal font-light leading-relaxed resize-none focus:outline-none focus:border-terracotta"
                            autoFocus
                        />
                        <div className="flex items-center gap-2">
                            <button
                                onClick={handleSave}
                                className="px-4 py-2 bg-terracotta text-white rounded-lg text-sm hover:bg-terracotta-dark transition-colors"
                            >
                                Save
                            </button>
                            <button
                                onClick={handleCancel}
                                className="px-4 py-2 bg-stone-200 text-deep-charcoal rounded-lg text-sm hover:bg-stone-300 transition-colors"
                            >
                                Cancel
                            </button>
                        </div>
                    </div>
                ) : (
                    // Display Mode
                    <>
                        {isEmpty ? (
                            <p className="text-muted-foreground font-light italic">
                                {isUserRequired
                                    ? "This is your voice. Click to add your knowledge."
                                    : "Click to add content."}
                            </p>
                        ) : (
                            <p className="text-deep-charcoal font-light leading-relaxed whitespace-pre-wrap">
                                {localContent}
                            </p>
                        )}

                        {/* Edit Affordance (Hover) */}
                        {isHovered && field.editable && (
                            <button
                                onClick={() => setIsEditing(true)}
                                className="absolute top-2 right-2 p-2 bg-white border border-stone-300 rounded-lg shadow-sm hover:bg-stone-50 transition-all animate-ritual-fade"
                                title="Edit this field"
                            >
                                <Pencil className="w-4 h-4 text-deep-charcoal" />
                            </button>
                        )}
                    </>
                )}
            </div>

            {/* AI Suggestion Indicator */}
            {isAIGenerated && !hasBeenEdited && !isEmpty && (
                <p className="mt-2 text-xs text-muted-foreground font-light italic">
                    Does this feel right? You can rewrite this entirely if you'd like.
                </p>
            )}
        </div>
    );
}
