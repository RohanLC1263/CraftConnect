"use client"

import { useEffect, useState } from 'react';
import { useStudio } from '@/contexts/StudioContext';
import { Sparkles, CheckCircle2, Loader2 } from 'lucide-react';

// ============================================================================
// PAGE 1: VISUAL ANALYSIS
// Purpose: Prove system intelligence and build trust
// Rules: NO warnings, NO user input, calm confident tone only
// ============================================================================

export default function VisualAnalysisPage() {
    const {
        missionReport,
        imageUrl,
        qualityReport,
        loading,
        setActivePage
    } = useStudio();

    // Track image loading state to prevent broken image display
    const [imageLoaded, setImageLoaded] = useState(false);
    const [imageError, setImageError] = useState(false);

    // Reset image state when URL changes
    useEffect(() => {
        if (imageUrl) {
            setImageLoaded(false);
            setImageError(false);
        }
    }, [imageUrl]);

    useEffect(() => {
        setActivePage('analysis');
    }, [setActivePage]);

    if (loading) {
        return (
            <div className="min-h-[60vh] flex flex-col items-center justify-center gap-4">
                <Loader2 className="w-8 h-8 text-terracotta animate-spin" />
                <p className="text-stone-500 font-light">Examining your artwork...</p>
            </div>
        );
    }

    if (!missionReport && !loading) {
        // Show loading state instead of error for in-progress missions
        return (
            <div className="min-h-[60vh] flex flex-col items-center justify-center gap-4">
                <Loader2 className="w-8 h-8 text-terracotta animate-spin" />
                <p className="text-stone-500 font-light">Examining your artwork...</p>
            </div>
        );
    }

    const isAnalyzing = !missionReport || ['IN_PROGRESS', 'PENDING', 'PROCESSING'].includes(missionReport.status?.toUpperCase() || '');

    return (
        <div className="max-w-6xl mx-auto px-4 py-8 animate-fade-up">
            {/* Header */}
            <header className="text-center mb-12">
                <h1 className="text-4xl md:text-5xl font-serif text-midnight-indigo tracking-tight mb-3">
                    Visual Analysis
                </h1>
                <p className="text-lg text-stone-500 font-light max-w-2xl mx-auto">
                    Your artwork was examined using visual inspection and cultural pattern recognition.
                </p>

                {/* Confidence Badge */}
                {missionReport && !isAnalyzing && (
                    <div className="inline-flex items-center gap-2 mt-6 px-4 py-2 bg-emerald-50 text-emerald-700 rounded-full">
                        <Sparkles className="w-4 h-4" />
                        <span className="font-medium">
                            {Math.round(missionReport.confidence_score * 100)}% Confidence
                        </span>
                    </div>
                )}
            </header>

            {/* Main Content: Two-Column Layout */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 lg:gap-12">
                {/* Left Column: Image Preview */}
                <div className="relative">
                    <div className="aspect-square bg-stone-100 rounded-xl overflow-hidden shadow-lg">
                        {imageUrl ? (
                            <>
                                {/* Show loading spinner while image is loading */}
                                {!imageLoaded && !imageError && (
                                    <div className="absolute inset-0 flex items-center justify-center bg-stone-100 z-10">
                                        <Loader2 className="w-8 h-8 text-terracotta animate-spin" />
                                    </div>
                                )}
                                {/* Show error state if image failed to load */}
                                {imageError && (
                                    <div className="w-full h-full flex items-center justify-center text-stone-400">
                                        Unable to load image
                                    </div>
                                )}
                                <img
                                    key={imageUrl}
                                    src={imageUrl}
                                    alt="Your uploaded artwork"
                                    className={`w-full h-full object-contain transition-opacity duration-300 ${isAnalyzing ? 'opacity-75' : ''
                                        } ${imageLoaded ? 'opacity-100' : 'opacity-0'}`}
                                    onLoad={() => setImageLoaded(true)}
                                    onError={() => {
                                        console.error('Failed to load image:', imageUrl);
                                        setImageError(true);
                                    }}
                                />
                            </>
                        ) : (
                            <div className="w-full h-full flex items-center justify-center text-stone-400">
                                <Loader2 className="w-6 h-6 animate-spin mr-2" />
                                Loading image...
                            </div>
                        )}

                        {/* Analysis Overlay */}
                        {isAnalyzing && (
                            <div className="absolute inset-0 bg-white/60 backdrop-blur-sm flex flex-col items-center justify-center gap-4">
                                <div className="w-16 h-16 border-4 border-terracotta border-t-transparent rounded-full animate-spin" />
                                <p className="text-midnight-indigo font-serif text-lg">Analyzing patterns...</p>
                            </div>
                        )}
                    </div>
                </div>

                {/* Right Column: AI Findings */}
                <div className="space-y-6">
                    {/* Detected Craft Identity */}
                    <div className="bg-white rounded-xl border border-stone-200 p-6 shadow-sm">
                        <h3 className="text-sm font-medium text-stone-400 uppercase tracking-wider mb-3">
                            Detected Craft Identity
                        </h3>
                        {missionReport && !isAnalyzing ? (
                            <div className="space-y-4">
                                <div className="flex items-center justify-between">
                                    <span className="text-2xl font-serif text-midnight-indigo">
                                        {missionReport.predicted_class.replace(/_/g, ' ')}
                                    </span>
                                    {missionReport.decision_type === 'AUTO_ACCEPT' && (
                                        <span className="flex items-center gap-1 text-sm text-emerald-600 bg-emerald-50 px-3 py-1 rounded-full">
                                            <CheckCircle2 className="w-4 h-4" />
                                            Verified
                                        </span>
                                    )}
                                </div>
                                <p className="text-stone-500 font-light">
                                    The visual patterns and artistic elements match characteristics of traditional {missionReport.predicted_class.toLowerCase().replace(/_/g, ' ')} craftsmanship.
                                </p>
                            </div>
                        ) : (
                            <div className="animate-pulse space-y-3">
                                <div className="h-8 bg-stone-200 rounded w-3/4" />
                                <div className="h-4 bg-stone-100 rounded w-full" />
                            </div>
                        )}
                    </div>

                    {/* Image Quality */}
                    {qualityReport && (
                        <div className="bg-white rounded-xl border border-stone-200 p-6 shadow-sm">
                            <h3 className="text-sm font-medium text-stone-400 uppercase tracking-wider mb-3">
                                Image Quality Assessment
                            </h3>
                            <div className="space-y-4">
                                {/* Quality Score */}
                                <div className="flex items-center justify-between">
                                    <span className="text-stone-600">Overall Quality</span>
                                    <div className="flex items-center gap-2">
                                        <div className="w-32 h-2 bg-stone-100 rounded-full overflow-hidden">
                                            <div
                                                className="h-full bg-emerald-500 rounded-full transition-all duration-500"
                                                style={{ width: `${qualityReport.quality_score}%` }}
                                            />
                                        </div>
                                        <span className="font-medium text-midnight-indigo">
                                            {qualityReport.quality_score}%
                                        </span>
                                    </div>
                                </div>

                                {/* Lighting */}
                                <div className="flex items-center justify-between">
                                    <span className="text-stone-600">Lighting</span>
                                    <span className={`font-medium ${qualityReport.lighting_quality === 'EXCELLENT' || qualityReport.lighting_quality === 'GOOD'
                                        ? 'text-emerald-600'
                                        : qualityReport.lighting_quality === 'FAIR'
                                            ? 'text-amber-600'
                                            : 'text-stone-600'
                                        }`}>
                                        {qualityReport.lighting_quality}
                                    </span>
                                </div>

                                {/* Composition */}
                                {qualityReport.composition && (
                                    <div className="flex items-center justify-between">
                                        <span className="text-stone-600">Composition</span>
                                        <span className="font-medium text-stone-700 capitalize">
                                            {qualityReport.composition.framing || 'Centered'}
                                        </span>
                                    </div>
                                )}
                            </div>
                        </div>
                    )}

                </div>
            </div>

            {/* Start Interview Section - Phase 5 Integration */}
            {missionReport && !isAnalyzing && (
                <div className="mt-12 bg-gradient-to-br from-orange-50 to-amber-50 rounded-2xl p-8 border border-orange-100 shadow-sm animate-fade-up">
                    <div className="flex flex-col md:flex-row items-center justify-between gap-8">
                        <div className="flex-1 text-center md:text-left">
                            <h2 className="text-2xl font-serif text-midnight-indigo mb-2">
                                Tell Us The Story
                            </h2>
                            <p className="text-stone-600 mb-4">
                                Visual analysis is complete. Now, help us create a richer story by answering 5 simple questions in your language.
                            </p>
                            <div className="flex flex-wrap gap-2 justify-center md:justify-start">
                                <span className="px-3 py-1 bg-white rounded-full text-xs font-medium text-stone-500 border border-stone-200">
                                    Voice Interface
                                </span>
                                <span className="px-3 py-1 bg-white rounded-full text-xs font-medium text-stone-500 border border-stone-200">
                                    5 Questions
                                </span>
                                <span className="px-3 py-1 bg-white rounded-full text-xs font-medium text-stone-500 border border-stone-200">
                                    ~2 Minutes
                                </span>
                            </div>
                        </div>

                        <div className="flex flex-col sm:flex-row gap-4">
                            <a
                                href={`/studio/${missionReport.mission_id}/interview?language=hi`}
                                className="flex items-center justify-center gap-2 px-6 py-3 bg-orange-600 text-white rounded-xl font-medium hover:bg-orange-700 transition-colors shadow-md hover:shadow-lg transform hover:-translate-y-0.5 transition-all"
                            >
                                <span className="text-xl">🎙️</span>
                                <div>
                                    <div className="text-sm opacity-90">Start Interview</div>
                                    <div className="font-bold">Hindi (हिंदी)</div>
                                </div>
                            </a>

                            <a
                                href={`/studio/${missionReport.mission_id}/interview?language=kn`}
                                className="flex items-center justify-center gap-2 px-6 py-3 bg-white text-orange-700 border-2 border-orange-200 rounded-xl font-medium hover:bg-orange-50 transition-colors"
                            >
                                <span className="text-xl">🎙️</span>
                                <div>
                                    <div className="text-sm opacity-90">Start Interview</div>
                                    <div className="font-bold">Kannada (ಕನ್ನಡ)</div>
                                </div>
                            </a>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}
