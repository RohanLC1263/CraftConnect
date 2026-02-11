"use client"

import { useEffect } from 'react';
import { useStudio } from '@/contexts/StudioContext';
import { ShieldCheck, User, MapPin, Palette, Layers, Sparkles, Loader2 } from 'lucide-react';

// ============================================================================
// PAGE 3: STORY & TRUST
// Purpose: Combine verified cultural context with human identity
// Rules: Clear distinction verified vs user-provided, non-blocking
// ============================================================================

export default function StoryTrustPage() {
    const {
        trustProfile,
        missionReport,
        userEdits,
        updateArtisanInfo,
        loading,
        setActivePage
    } = useStudio();

    useEffect(() => {
        setActivePage('story');
    }, [setActivePage]);

    const { artisanInfo } = userEdits;

    if (loading) {
        return (
            <div className="min-h-[60vh] flex flex-col items-center justify-center gap-4">
                <Loader2 className="w-8 h-8 text-terracotta animate-spin" />
                <p className="text-stone-500 font-light">Loading cultural context...</p>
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
            {/* Header */}
            <header className="text-center mb-12">
                <h1 className="text-4xl md:text-5xl font-serif text-midnight-indigo tracking-tight mb-3">
                    Maker's Mark
                </h1>
                <p className="text-lg text-stone-500 font-light max-w-2xl mx-auto">
                    Cultural identity and artisan provenance—where AI verification meets human story.
                </p>
            </header>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
                {/* Left Column: System-Verified (Read-Only) */}
                <div className="space-y-6">
                    <div className="flex items-center gap-2 mb-4">
                        <ShieldCheck className="w-5 h-5 text-emerald-600" />
                        <h2 className="text-lg font-medium text-midnight-indigo">
                            System Verified
                        </h2>
                        <span className="text-xs text-emerald-600 bg-emerald-50 px-2 py-0.5 rounded-full ml-auto">
                            Read-only
                        </span>
                    </div>

                    <div className="bg-gradient-to-br from-emerald-50/50 to-white border border-emerald-100 rounded-xl p-6 space-y-5">
                        {/* Craft Identity */}
                        <div className="space-y-1">
                            <div className="flex items-center gap-2 text-sm text-stone-500">
                                <Sparkles className="w-4 h-4" />
                                Craft Identity
                            </div>
                            <p className="text-xl font-serif text-midnight-indigo">
                                {trustProfile?.craft_identity?.replace(/_/g, ' ') || missionReport?.predicted_class?.replace(/_/g, ' ') || '—'}
                            </p>
                            {trustProfile?.confidence && (
                                <span className={`text-xs px-2 py-0.5 rounded ${trustProfile.confidence === 'HIGH'
                                    ? 'bg-emerald-100 text-emerald-700'
                                    : 'bg-amber-100 text-amber-700'
                                    }`}>
                                    {trustProfile.confidence} Confidence
                                </span>
                            )}
                        </div>

                        {/* Region */}
                        <div className="space-y-1">
                            <div className="flex items-center gap-2 text-sm text-stone-500">
                                <MapPin className="w-4 h-4" />
                                Region / Origin
                            </div>
                            <p className="text-lg text-midnight-indigo">
                                {trustProfile?.region || '—'}
                                {trustProfile?.sub_region && (
                                    <span className="text-stone-500 font-light"> / {trustProfile.sub_region}</span>
                                )}
                            </p>
                        </div>

                        {/* Technique */}
                        <div className="space-y-1">
                            <div className="flex items-center gap-2 text-sm text-stone-500">
                                <Palette className="w-4 h-4" />
                                Technique
                            </div>
                            <p className="text-lg text-midnight-indigo">
                                {trustProfile?.technique || '—'}
                            </p>
                        </div>

                        {/* Materials */}
                        {trustProfile?.materials && trustProfile.materials.length > 0 && (
                            <div className="space-y-1">
                                <div className="flex items-center gap-2 text-sm text-stone-500">
                                    <Layers className="w-4 h-4" />
                                    Materials
                                </div>
                                <div className="flex flex-wrap gap-2">
                                    {trustProfile.materials.map((material, i) => (
                                        <span
                                            key={i}
                                            className="px-2 py-1 bg-white border border-stone-200 rounded text-sm text-stone-700"
                                        >
                                            {material}
                                        </span>
                                    ))}
                                </div>
                            </div>
                        )}

                        {/* Cultural Significance */}
                        {trustProfile?.cultural_significance && (
                            <div className="space-y-1 pt-4 border-t border-emerald-100">
                                <div className="text-sm text-stone-500">Cultural Significance</div>
                                <p className="text-stone-700 font-light italic">
                                    "{trustProfile.cultural_significance}"
                                </p>
                            </div>
                        )}
                    </div>
                </div>

                {/* Right Column: User-Provided (Editable) */}
                <div className="space-y-6">
                    <div className="flex items-center gap-2 mb-4">
                        <User className="w-5 h-5 text-terracotta" />
                        <h2 className="text-lg font-medium text-midnight-indigo">
                            Your Story
                        </h2>
                        <span className="text-xs text-stone-500 bg-stone-100 px-2 py-0.5 rounded-full ml-auto">
                            Optional
                        </span>
                    </div>

                    <div className="bg-white border border-stone-200 rounded-xl p-6 space-y-6">
                        {/* Artisan Name */}
                        <div className="space-y-2">
                            <label className="block text-sm font-medium text-stone-700">
                                Artisan / Community Name
                            </label>
                            <input
                                type="text"
                                value={artisanInfo.name}
                                onChange={(e) => updateArtisanInfo({ name: e.target.value })}
                                className="w-full px-4 py-3 bg-white border border-stone-200 rounded-lg focus:ring-2 focus:ring-terracotta/30 focus:border-terracotta outline-none transition-all"
                                placeholder="e.g., Kala Raksha Collective"
                            />
                            <p className="text-xs text-stone-400">
                                The individual artisan or cooperative who created this work
                            </p>
                        </div>

                        {/* Years of Experience */}
                        <div className="space-y-2">
                            <label className="block text-sm font-medium text-stone-700">
                                Years of Experience
                            </label>
                            <input
                                type="text"
                                value={artisanInfo.yearsOfExperience}
                                onChange={(e) => updateArtisanInfo({ yearsOfExperience: e.target.value })}
                                className="w-full px-4 py-3 bg-white border border-stone-200 rounded-lg focus:ring-2 focus:ring-terracotta/30 focus:border-terracotta outline-none transition-all"
                                placeholder="e.g., 15+ years, 3 generations"
                            />
                        </div>

                        {/* Certifications */}
                        <div className="space-y-2">
                            <label className="block text-sm font-medium text-stone-700">
                                Certifications & Awards
                                <span className="text-stone-400 font-normal ml-2">(Optional)</span>
                            </label>
                            <textarea
                                value={artisanInfo.certifications}
                                onChange={(e) => updateArtisanInfo({ certifications: e.target.value })}
                                rows={3}
                                className="w-full px-4 py-3 bg-white border border-stone-200 rounded-lg focus:ring-2 focus:ring-terracotta/30 focus:border-terracotta outline-none transition-all resize-y"
                                placeholder="e.g., GI Certified, National Award Winner 2022..."
                            />
                        </div>

                        {/* Trust Note */}
                        <div className="pt-4 border-t border-stone-100">
                            <p className="text-sm text-stone-500 font-light">
                                <strong className="text-stone-700">Why this matters:</strong> Buyer trust increases significantly when they know the maker's story. This information is never mandatory, but it helps connect your craft to the people who will treasure it.
                            </p>
                        </div>
                    </div>

                    {/* Auto-save indicator */}
                    <div className="text-center text-sm text-stone-400">
                        Changes are saved automatically
                    </div>
                </div>
            </div>
        </div>
    );
}
