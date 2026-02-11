"use client"

import type { PrivateCollectionProps, CatalogEntry } from '@/types/private-collection';
import { Button } from '@/components/ui/button';
import { Trash2 } from 'lucide-react';
import { useTranslation } from 'react-i18next';

function CatalogEntryCard({ entry, onClick, onDelete }: {
    entry: CatalogEntry;
    onClick?: () => void;
    onDelete?: () => void;
}) {
    const { t } = useTranslation();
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

                {onDelete && (
                    <button
                        type="button"
                        onClick={(e) => {
                            e.preventDefault();
                            e.stopPropagation();
                            onDelete();
                        }}
                        className="absolute top-3 right-3 z-20 inline-flex items-center justify-center h-9 w-9 rounded-full bg-white/90 backdrop-blur-md border border-stone-200 text-stone-700 hover:bg-white hover:text-red-600 transition-colors shadow-sm"
                        aria-label={t("collection.card.delete")}
                        title={t("collection.card.delete")}
                    >
                        <Trash2 size={16} />
                    </button>
                )}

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
                    {t("collection.card.entry_prefix")}{entry.catalog_entry_id}
                </p>

                {/* Title */}
                <h3 className="text-lg font-serif font-medium text-midnight-indigo leading-tight">
                    {entry.title}
                </h3>

                {/* Date */}
                <p className="text-sm text-muted-foreground font-light">
                    {t("collection.card.cataloged_prefix")} {formattedDate}
                </p>

                {/* State */}
                <p className="text-xs text-forest-jade font-medium">
                    {t("collection.card.state_sealed")}
                </p>
            </div>
        </div>
    );
}

function CreateNewEntry({ onClick }: { onClick?: () => void }) {
    const { t } = useTranslation();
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
                        {t("collection.create.title")}
                    </p>
                </div>
            </div>
            <div className="mt-4 space-y-1">
                <p className="text-sm text-muted-foreground font-light text-center">
                    {t("collection.create.subtitle")}
                </p>
            </div>
        </div>
    );
}

export function PrivateCollection({
    entries,
    onEntryClick,
    onCreateNew,
    onDeleteEntry,
    onDeleteAll,
    className = ''
}: PrivateCollectionProps) {
    const { t } = useTranslation();
    return (
        <div className={`min-h-screen bg-canvas ${className}`}>
            {/* Header */}
            <div className="max-w-7xl mx-auto px-8 py-12 space-y-6">
                <div className="text-center space-y-3">
                    <h1 className="text-5xl md:text-6xl font-serif font-normal text-midnight-indigo tracking-tight">
                        {t("collection.title")}
                    </h1>
                    <p className="text-lg text-muted-foreground font-light leading-relaxed max-w-2xl mx-auto">
                        {t("collection.subtitle")}
                    </p>
                </div>

                {/* Entry Count */}
                {entries.length > 0 && (
                    <div className="text-center space-y-4">
                        <p className="text-sm text-muted-foreground font-light">
                            {entries.length === 1 ? t("collection.count_one", { count: 1 }) : t("collection.count_other", { count: entries.length })}
                        </p>
                        {onDeleteAll && (
                            <div className="flex justify-center">
                                <Button
                                    variant="destructive"
                                    className="rounded-full px-6 shadow-lg transition-all hover:scale-105"
                                    onClick={onDeleteAll}
                                >
                                    <Trash2 className="mr-2 h-4 w-4" />
                                    {t("collection.btn.delete_all")}
                                </Button>
                            </div>
                        )}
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
                                onDelete={onDeleteEntry ? () => onDeleteEntry(entry.catalog_entry_id) : undefined}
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
                                {t("collection.empty.title")}
                            </h2>
                            <p className="text-base text-muted-foreground font-light max-w-md mx-auto">
                                {t("collection.empty.desc")}
                            </p>
                        </div>
                    </div>
                )}
            </div>
        </div>
    );
}
