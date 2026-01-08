"use client"

import type { PrivateCollectionProps, CatalogEntry } from '@/types/private-collection';

function CatalogEntryCard({ entry, onClick }: {
    entry: CatalogEntry;
    onClick?: () => void;
}) {
    const formattedDate = new Date(entry.cataloged_date).toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'long',
        day: 'numeric'
    });

    return (
        <div
            onClick={onClick}
            className="
        group
        cursor-pointer
        transition-all
        duration-ritual
        hover:scale-[1.02]
      "
        >
            {/* Framed Artwork */}
            <div className="relative aspect-[4/3] bg-white border-2 border-stone-300 rounded-lg shadow-[0_2px_8px_rgba(0,0,0,0.04),0_1px_2px_rgba(0,0,0,0.02)] overflow-hidden">
                {/* Matting */}
                <div className="absolute inset-4 border border-stone-200 rounded-sm pointer-events-none z-10" />

                {/* Image */}
                <img
                    src={entry.image_url}
                    alt={entry.title}
                    className="absolute inset-0 w-full h-full object-cover p-6"
                />
            </div>

            {/* Metadata */}
            <div className="mt-4 space-y-1">
                {/* Catalog ID */}
                <p className="text-xs uppercase tracking-wider text-muted-foreground">
                    Entry #{entry.catalog_entry_id}
                </p>

                {/* Title */}
                <h3 className="text-lg font-serif font-medium text-midnight-indigo leading-tight">
                    {entry.title}
                </h3>

                {/* Date */}
                <p className="text-sm text-muted-foreground font-light">
                    Cataloged {formattedDate}
                </p>

                {/* State */}
                <p className="text-xs text-forest-jade font-medium">
                    Prepared for Exhibition
                </p>
            </div>
        </div>
    );
}

function CreateNewEntry({ onClick }: { onClick?: () => void }) {
    return (
        <div
            onClick={onClick}
            className="
        cursor-pointer
        transition-all
        duration-ritual
        hover:scale-[1.02]
      "
        >
            <div className="relative aspect-[4/3] bg-canvas border-2 border-dashed border-stone-300 rounded-lg flex items-center justify-center">
                <div className="text-center space-y-3">
                    <div className="w-16 h-16 mx-auto rounded-full bg-stone-100 flex items-center justify-center">
                        <span className="text-3xl text-stone-400">+</span>
                    </div>
                    <p className="text-base font-serif text-deep-charcoal">
                        Create New Work
                    </p>
                </div>
            </div>
            <div className="mt-4 space-y-1">
                <p className="text-sm text-muted-foreground font-light text-center">
                    Begin a new documentation
                </p>
            </div>
        </div>
    );
}

export function PrivateCollection({
    entries,
    onEntryClick,
    onCreateNew,
    className = ''
}: PrivateCollectionProps) {
    return (
        <div className={`min-h-screen bg-canvas ${className}`}>
            {/* Header */}
            <div className="max-w-7xl mx-auto px-8 py-12 space-y-6">
                <div className="text-center space-y-3">
                    <h1 className="text-5xl md:text-6xl font-serif font-normal text-midnight-indigo tracking-tight">
                        The Private Collection
                    </h1>
                    <p className="text-lg text-muted-foreground font-light leading-relaxed max-w-2xl mx-auto">
                        Your documented works, archived and prepared for exhibition.
                    </p>
                </div>

                {/* Entry Count */}
                {entries.length > 0 && (
                    <div className="text-center">
                        <p className="text-sm text-muted-foreground font-light">
                            {entries.length} {entries.length === 1 ? 'entry' : 'entries'} cataloged
                        </p>
                    </div>
                )}
            </div>

            {/* Masonry Layout */}
            <div className="max-w-7xl mx-auto px-8 pb-12">
                <div className="columns-1 md:columns-2 lg:columns-3 gap-8 space-y-8">
                    {/* Create New Entry (subtle, at top) */}
                    {onCreateNew && (
                        <div className="break-inside-avoid">
                            <CreateNewEntry onClick={onCreateNew} />
                        </div>
                    )}

                    {/* Catalog Entries */}
                    {entries.map((entry) => (
                        <div key={entry.catalog_entry_id} className="break-inside-avoid">
                            <CatalogEntryCard
                                entry={entry}
                                onClick={() => onEntryClick?.(entry.catalog_entry_id)}
                            />
                        </div>
                    ))}
                </div>

                {/* Empty State */}
                {entries.length === 0 && (
                    <div className="text-center py-24 space-y-6">
                        <div className="w-24 h-24 mx-auto rounded-full bg-stone-100 flex items-center justify-center">
                            <span className="text-4xl text-stone-300">◇</span>
                        </div>
                        <div className="space-y-2">
                            <h2 className="text-2xl font-serif text-midnight-indigo">
                                Your Archive Awaits
                            </h2>
                            <p className="text-base text-muted-foreground font-light max-w-md mx-auto">
                                Completed catalog entries will appear here once sealed and prepared for exhibition.
                            </p>
                        </div>
                    </div>
                )}
            </div>
        </div>
    );
}
