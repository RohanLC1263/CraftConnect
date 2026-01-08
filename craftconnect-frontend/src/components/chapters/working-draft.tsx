"use client"

import type { WorkingDraftProps } from '@/types/working-draft';
import { StateIndicator } from '@/components/state-indicator';
import { EditableField } from '@/components/ui/editable-field';

export function WorkingDraft({
    imageUrl,
    draftData,
    onFieldEdit,
    className = ''
}: WorkingDraftProps) {
    const handleFieldEdit = (fieldId: string) => (newContent: string) => {
        onFieldEdit?.(fieldId, newContent);
    };

    return (
        <div className={`min-h-screen bg-white ${className}`}>
            {/* State Indicator */}
            <div className="fixed top-8 right-8 z-10">
                <StateIndicator state="REVIEWED_DRAFT" />
            </div>

            {/* Two-Column Editorial Layout */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-editorial-generous p-8 md:p-12">
                {/* Left Column: Sticky Framed Artwork */}
                <div className="lg:sticky lg:top-8 lg:self-start">
                    <div className="space-y-6 animate-ritual-fade">
                        {/* Chapter Title */}
                        <div className="space-y-2">
                            <h1 className="text-4xl md:text-5xl font-serif font-medium text-midnight-indigo tracking-tight">
                                The Working Draft
                            </h1>
                            <p className="text-lg text-muted-foreground font-light leading-relaxed">
                                Shaping the language of your craft.
                            </p>
                        </div>

                        {/* Framed Image */}
                        <div className="relative aspect-[4/3] border-2 border-stone-300 rounded-lg bg-white shadow-[0_2px_8px_rgba(0,0,0,0.04),0_1px_2px_rgba(0,0,0,0.02)]">
                            {/* Matting */}
                            <div className="absolute inset-6 md:inset-12 border border-stone-200 rounded-sm" />

                            {/* Image */}
                            <img
                                src={imageUrl}
                                alt="Your work"
                                className="absolute inset-0 w-full h-full object-contain p-8 md:p-16"
                            />
                        </div>

                        {/* Manuscript Note */}
                        <div className="p-6 bg-canvas/50 rounded-lg border border-stone-200">
                            <p className="text-sm text-deep-charcoal leading-relaxed">
                                This is a collaborative draft. AI suggestions appear on a soft background—feel free to rewrite them entirely. Your voice matters most.
                            </p>
                        </div>
                    </div>
                </div>

                {/* Right Column: Scrollable Manuscript */}
                <div className="space-y-editorial-generous">
                    {/* Manuscript Header */}
                    <div className="space-y-2">
                        <h2 className="text-2xl font-serif text-midnight-indigo">
                            The Manuscript
                        </h2>
                        <p className="text-sm text-muted-foreground font-light leading-relaxed">
                            Edit any section by clicking on it. Your changes are saved automatically.
                        </p>
                    </div>

                    {/* Title */}
                    <EditableField
                        field={draftData.title}
                        onEdit={handleFieldEdit(draftData.title.id)}
                    />

                    {/* Description */}
                    <EditableField
                        field={draftData.description}
                        onEdit={handleFieldEdit(draftData.description.id)}
                    />

                    {/* Bullet Points */}
                    <div className="space-y-4">
                        <h3 className="text-lg font-serif text-midnight-indigo">
                            Key Features
                        </h3>
                        {draftData.bullet_points.map((bullet) => (
                            <EditableField
                                key={bullet.id}
                                field={bullet}
                                onEdit={handleFieldEdit(bullet.id)}
                            />
                        ))}
                    </div>

                    {/* Non-AI Fields Section */}
                    <div className="pt-editorial-generous border-t border-stone-200 space-y-editorial-generous">
                        <div className="space-y-2">
                            <h3 className="text-lg font-serif text-midnight-indigo">
                                Essential Details
                            </h3>
                            <p className="text-sm text-muted-foreground font-light leading-relaxed">
                                These fields require your direct knowledge. AI cannot verify physical materials or care requirements.
                            </p>
                        </div>

                        {/* Materials */}
                        <EditableField
                            field={draftData.materials}
                            onEdit={handleFieldEdit(draftData.materials.id)}
                        />

                        {/* Care Instructions */}
                        <EditableField
                            field={draftData.care_instructions}
                            onEdit={handleFieldEdit(draftData.care_instructions.id)}
                        />

                        {/* Artisan Attribution */}
                        <EditableField
                            field={draftData.artisan_attribution}
                            onEdit={handleFieldEdit(draftData.artisan_attribution.id)}
                        />
                    </div>

                    {/* Gentle Encouragement */}
                    <div className="pt-editorial-generous border-t border-stone-200">
                        <p className="text-sm text-muted-foreground font-light italic text-center">
                            We can try a different angle. You can rewrite this entirely if you'd like.
                        </p>
                    </div>
                </div>
            </div>
        </div>
    );
}
