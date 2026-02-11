"use client"

import { useEffect, useState } from 'react';
import { useStudio } from '@/contexts/StudioContext';
import { Sparkles, X, Plus, Loader2 } from 'lucide-react';

// ============================================================================
// PAGE 2: DRAFT LISTING
// Purpose: Deliver immediate, editable value
// Rules: Everything editable, NO validation, NO warnings
// ============================================================================

export default function DraftListingPage() {
    const {
        listingDraft,
        missionReport,
        userEdits,
        updateListingDraft,
        loading,
        setActivePage
    } = useStudio();

    // Local state for form fields (merged from AI + user edits)
    const [title, setTitle] = useState('');
    const [shortDesc, setShortDesc] = useState('');
    const [fullDesc, setFullDesc] = useState('');
    const [features, setFeatures] = useState<string[]>([]);
    const [tags, setTags] = useState<string[]>([]);
    const [newTag, setNewTag] = useState('');
    const [newFeature, setNewFeature] = useState('');

    useEffect(() => {
        setActivePage('draft');
    }, [setActivePage]);

    // Initialize from AI draft + user edits
    useEffect(() => {
        if (listingDraft) {
            // Helper to extract content safe from ListingField object or string
            const getVal = (field: any) => field?.content || field || '';
            const getArray = (field: any) => {
                if (Array.isArray(field)) {
                    // Check if array of objects (ListingField) or strings
                    return field.map((f: any) => f?.content || f);
                }
                return [];
            };
            // Helper to strip citation markers like [MAD-002], [GND-001], etc.
            const stripCitations = (text: string) => text.replace(/\s*\[[A-Z]{2,4}-\d{3}\]/g, '');

            setTitle(userEdits.listingDraft.title || getVal(listingDraft.title));
            setShortDesc(userEdits.listingDraft.short_description || getVal(listingDraft.short_description));
            // Full description - strip citation markers for clean display
            const rawDesc = userEdits.listingDraft.full_description || getVal(listingDraft.full_description) || missionReport?.story_text || '';
            setFullDesc(stripCitations(rawDesc));

            setFeatures(userEdits.listingDraft.features || getArray(listingDraft.bullet_points) || []);
            setTags(userEdits.listingDraft.tags || listingDraft.tags || []);
        }
    }, [listingDraft, missionReport, userEdits.listingDraft]);

    // Auto-save edits to context
    const handleTitleChange = (value: string) => {
        setTitle(value);
        updateListingDraft({ title: value });
    };

    const handleShortDescChange = (value: string) => {
        setShortDesc(value);
        updateListingDraft({ short_description: value });
    };

    const handleFullDescChange = (value: string) => {
        setFullDesc(value);
        updateListingDraft({ full_description: value });
    };

    const addTag = () => {
        if (newTag.trim() && !tags.includes(newTag.trim())) {
            const updated = [...tags, newTag.trim().toLowerCase()];
            setTags(updated);
            updateListingDraft({ tags: updated });
            setNewTag('');
        }
    };

    const removeTag = (tag: string) => {
        const updated = tags.filter(t => t !== tag);
        setTags(updated);
        updateListingDraft({ tags: updated });
    };

    const addFeature = () => {
        if (newFeature.trim()) {
            const updated = [...features, newFeature.trim()];
            setFeatures(updated);
            updateListingDraft({ features: updated });
            setNewFeature('');
        }
    };

    const removeFeature = (index: number) => {
        const updated = features.filter((_, i) => i !== index);
        setFeatures(updated);
        updateListingDraft({ features: updated });
    };

    const updateFeature = (index: number, value: string) => {
        const updated = [...features];
        updated[index] = value;
        setFeatures(updated);
        updateListingDraft({ features: updated });
    };

    if (loading) {
        return (
            <div className="min-h-[60vh] flex flex-col items-center justify-center gap-4">
                <Loader2 className="w-8 h-8 text-terracotta animate-spin" />
                <p className="text-stone-500 font-light">Loading draft...</p>
            </div>
        );
    }

    if (!missionReport && !loading) {
        return (
            <div className="min-h-[60vh] flex flex-col items-center justify-center gap-4">
                <div className="text-amber-500 font-medium text-lg">Unable to load mission data</div>
                <p className="text-stone-500">Please try refreshing the page.</p>
            </div>
        );
    }

    return (
        <div className="max-w-4xl mx-auto px-4 py-8 animate-fade-up">
            {/* Banner */}
            <header className="text-center mb-10">
                <div className="inline-flex items-center gap-2 px-4 py-2 bg-turmeric/10 text-turmeric rounded-full mb-4">
                    <Sparkles className="w-4 h-4" />
                    <span className="text-sm font-medium">AI-Generated Working Draft</span>
                </div>
                <h1 className="text-4xl md:text-5xl font-serif text-midnight-indigo tracking-tight mb-3">
                    Draft Listing
                </h1>
                <p className="text-lg text-stone-500 font-light max-w-2xl mx-auto">
                    Generated from visual and cultural analysis. Edit freely—every field is yours to customize.
                </p>
            </header>

            {/* Form */}
            <div className="space-y-8">
                {/* Product Title */}
                <div className="space-y-2">
                    <label className="block text-sm font-medium text-stone-700">
                        Product Title
                    </label>
                    <input
                        type="text"
                        value={title}
                        onChange={(e) => handleTitleChange(e.target.value)}
                        className="w-full px-4 py-3 bg-white border border-stone-200 rounded-lg focus:ring-2 focus:ring-terracotta/30 focus:border-terracotta outline-none transition-all text-lg"
                        placeholder="Enter product title..."
                    />
                </div>

                {/* Short Description */}
                <div className="space-y-2">
                    <label className="block text-sm font-medium text-stone-700">
                        Short Description
                    </label>
                    <input
                        type="text"
                        value={shortDesc}
                        onChange={(e) => handleShortDescChange(e.target.value)}
                        className="w-full px-4 py-3 bg-white border border-stone-200 rounded-lg focus:ring-2 focus:ring-terracotta/30 focus:border-terracotta outline-none transition-all"
                        placeholder="A brief tagline for your product..."
                    />
                </div>

                {/* Full Description (AI-styled) */}
                <div className="space-y-2">
                    <label className="block text-sm font-medium text-stone-700">
                        Full Description
                    </label>
                    <div className="relative">
                        <textarea
                            value={fullDesc}
                            onChange={(e) => handleFullDescChange(e.target.value)}
                            rows={8}
                            className="w-full px-4 py-3 bg-amber-50/50 border-l-4 border-l-turmeric border border-stone-200 rounded-lg focus:ring-2 focus:ring-terracotta/30 focus:border-terracotta outline-none transition-all resize-y"
                            placeholder="Your product story..."
                        />
                        <span className="absolute top-2 right-3 text-xs text-stone-400 bg-white/80 px-2 py-0.5 rounded">
                            AI Suggestion
                        </span>
                    </div>
                </div>

                {/* Key Features */}
                <div className="space-y-3">
                    <label className="block text-sm font-medium text-stone-700">
                        Key Features
                    </label>
                    <div className="space-y-2">
                        {features.map((feature, index) => (
                            <div key={index} className="flex items-center gap-2">
                                <span className="text-terracotta">•</span>
                                <input
                                    type="text"
                                    value={feature}
                                    onChange={(e) => updateFeature(index, e.target.value)}
                                    className="flex-1 px-3 py-2 bg-white border border-stone-200 rounded-lg focus:ring-2 focus:ring-terracotta/30 focus:border-terracotta outline-none transition-all text-sm"
                                />
                                <button
                                    onClick={() => removeFeature(index)}
                                    className="p-1.5 text-stone-400 hover:text-red-500 hover:bg-red-50 rounded transition-colors"
                                >
                                    <X className="w-4 h-4" />
                                </button>
                            </div>
                        ))}
                        <div className="flex items-center gap-2">
                            <span className="text-stone-300">•</span>
                            <input
                                type="text"
                                value={newFeature}
                                onChange={(e) => setNewFeature(e.target.value)}
                                onKeyDown={(e) => e.key === 'Enter' && addFeature()}
                                className="flex-1 px-3 py-2 bg-stone-50 border border-dashed border-stone-300 rounded-lg focus:ring-2 focus:ring-terracotta/30 focus:border-terracotta outline-none transition-all text-sm"
                                placeholder="Add a feature..."
                            />
                            <button
                                onClick={addFeature}
                                className="p-1.5 text-stone-400 hover:text-emerald-500 hover:bg-emerald-50 rounded transition-colors"
                            >
                                <Plus className="w-4 h-4" />
                            </button>
                        </div>
                    </div>
                </div>

                {/* Tags */}
                <div className="space-y-3">
                    <label className="block text-sm font-medium text-stone-700">
                        Tags
                    </label>
                    <div className="flex flex-wrap gap-2">
                        {tags.map((tag) => (
                            <span
                                key={tag}
                                className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-stone-100 text-stone-700 rounded-full text-sm group hover:bg-stone-200 transition-colors"
                            >
                                #{tag}
                                <button
                                    onClick={() => removeTag(tag)}
                                    className="opacity-50 group-hover:opacity-100 hover:text-red-500 transition-opacity"
                                >
                                    <X className="w-3 h-3" />
                                </button>
                            </span>
                        ))}
                        <div className="inline-flex items-center">
                            <input
                                type="text"
                                value={newTag}
                                onChange={(e) => setNewTag(e.target.value)}
                                onKeyDown={(e) => e.key === 'Enter' && addTag()}
                                className="w-28 px-3 py-1.5 bg-transparent border border-dashed border-stone-300 rounded-full text-sm focus:ring-2 focus:ring-terracotta/30 focus:border-terracotta outline-none transition-all"
                                placeholder="+ Add tag"
                            />
                        </div>
                    </div>
                </div>

                {/* Suggested Price Range */}
                {null}
            </div>

            {/* Auto-save indicator */}
            <div className="mt-8 text-center text-sm text-stone-400">
                Changes are saved automatically
            </div>
        </div>
    );
}
