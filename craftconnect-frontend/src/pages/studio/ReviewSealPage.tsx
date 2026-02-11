"use client"

import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useStudio } from '@/contexts/StudioContext';
import {
    Check, AlertCircle, ArrowRight, RefreshCw, Archive,
    Eye, PenTool, Loader2
} from 'lucide-react';

// ============================================================================
// PAGE 4: REVIEW & SEAL
// Purpose: Final decision and readiness clarity
// Rules: ONLY evaluative page, every warning includes action
// ============================================================================

export default function ReviewSealPage() {
    const navigate = useNavigate();
    const {
        missionId,
        readinessReport,
        missionReport,
        qualityReport,
        listingDraft,
        userEdits,
        sealMission,
        loading,
        setActivePage
    } = useStudio();

    const [isSealing, setIsSealing] = useState(false);
    const [sealError, setSealError] = useState<string | null>(null);

    useEffect(() => {
        setActivePage('review');
    }, [setActivePage]);

    const handleSeal = async () => {
        try {
            setIsSealing(true);
            setSealError(null);
            await sealMission();
            navigate('/collection');
        } catch (err) {
            setSealError('Failed to seal mission. Please try again.');
        } finally {
            setIsSealing(false);
        }
    };

    const navigateToPage = (page: string) => {
        if (missionId) {
            navigate(`/studio/${missionId}/${page}`);
        }
    };

    if (loading) {
        return (
            <div className="min-h-[60vh] flex flex-col items-center justify-center gap-4">
                <Loader2 className="w-8 h-8 text-terracotta animate-spin" />
                <p className="text-stone-500 font-light">Loading readiness report...</p>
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

    const readiness = readinessReport;

    const getListingValue = (value: unknown): string => {
        if (!value) return '';
        if (typeof value === 'string') return value;
        if (typeof value === 'object' && value !== null && 'content' in value) {
            const c = (value as { content?: unknown }).content;
            return typeof c === 'string' ? c : '';
        }
        return '';
    };

    const pickText = (userValue: unknown, draftValue: unknown, fallbackValue?: unknown): string => {
        const userText = getListingValue(userValue).trim();
        if (userText.length > 0) return userText;
        const draftText = getListingValue(draftValue).trim();
        if (draftText.length > 0) return draftText;
        return getListingValue(fallbackValue).trim();
    };

    const derivedTitle = pickText(userEdits.listingDraft.title, listingDraft?.title);
    const derivedFullDesc = pickText(
        userEdits.listingDraft.full_description,
        listingDraft?.full_description,
        missionReport?.story_text,
    );

    const checklistItems = [
        {
            key: 'image_quality',
            label: 'Image Quality',
            page: 'analysis',
            icon: Eye,
            passed: typeof qualityReport?.quality_score === 'number' ? qualityReport.quality_score >= 60 : Boolean(missionReport),
            advice: 'Use a clear, well-lit photo with the full artwork in frame.',
        },
        {
            key: 'craft_identity',
            label: 'Craft Identity Verified',
            page: 'analysis',
            icon: Eye,
            passed: Boolean(missionReport?.predicted_class) && (missionReport?.confidence_score || 0) >= 0.7,
            advice: 'If the craft identity looks wrong, re-run analysis with a cleaner image.',
        },
        {
            key: 'listing_content',
            label: 'Listing Content Complete',
            page: 'draft',
            icon: PenTool,
            passed: derivedTitle.length > 0 && derivedFullDesc.length > 0,
            advice: 'Add a title and full description so buyers understand the work clearly.',
        },
    ];

    const missingItems = checklistItems.filter((i) => !i.passed);
    const isReady = Boolean(readiness) && missingItems.length === 0;

    const passedCount = checklistItems.filter(item => item.passed).length;

    return (
        <div className="max-w-3xl mx-auto px-4 py-8 animate-fade-up">
            {/* Header */}
            <header className="text-center mb-12">
                <h1 className="text-4xl md:text-5xl font-serif text-midnight-indigo tracking-tight mb-3">
                    Curator's Seal
                </h1>
                <p className="text-lg text-stone-500 font-light max-w-2xl mx-auto">
                    Final review before public exhibition. This is where craft becomes catalog.
                </p>
            </header>

            {/* Readiness Summary */}
            <div className={`rounded-2xl p-8 mb-8 text-center ${isReady
                ? 'bg-gradient-to-br from-emerald-50 to-emerald-100/50 border border-emerald-200'
                : 'bg-gradient-to-br from-amber-50 to-amber-100/50 border border-amber-200'
                }`}>
                {/* Readiness Level Badge */}
                <div className={`inline-flex items-center gap-2 px-4 py-2 rounded-full text-sm font-medium mb-4 ${isReady
                    ? 'bg-emerald-100 text-emerald-700'
                    : 'bg-amber-100 text-amber-700'
                    }`}>
                    {isReady ? <Check className="w-4 h-4" /> : <AlertCircle className="w-4 h-4" />}
                    {isReady ? 'Ready to Seal' : 'Needs Updates'}
                </div>

                {/* Score */}
                <div className="text-5xl font-serif text-midnight-indigo mb-2">
                    {typeof readiness?.metadata_mapping?.overall_score === 'number'
                        ? readiness.metadata_mapping.overall_score
                        : (passedCount / checklistItems.length * 100).toFixed(0)}%
                </div>
                <p className="text-stone-500">
                    {passedCount} of {checklistItems.length} requirements complete
                </p>

                {!readiness && (
                    <p className="text-sm text-stone-500 mt-3">
                        Readiness report is still generating. Please wait a moment and refresh.
                    </p>
                )}
            </div>

            {/* Checklist */}
            <div className="bg-white border border-stone-200 rounded-xl overflow-hidden mb-8">
                <div className="px-6 py-4 bg-stone-50 border-b border-stone-200">
                    <h3 className="font-medium text-midnight-indigo">Readiness Checklist</h3>
                </div>
                <div className="divide-y divide-stone-100">
                    {checklistItems.map((item) => {
                        const Icon = item.icon;
                        return (
                            <div
                                key={item.key}
                                className="flex items-center justify-between px-6 py-4 hover:bg-stone-50 transition-colors"
                            >
                                <div className="flex items-center gap-3">
                                    {item.passed ? (
                                        <span className="flex items-center justify-center w-6 h-6 rounded-full bg-emerald-100 text-emerald-600">
                                            <Check className="w-4 h-4" />
                                        </span>
                                    ) : (
                                        <span className="flex items-center justify-center w-6 h-6 rounded-full bg-amber-100 text-amber-600">
                                            <AlertCircle className="w-4 h-4" />
                                        </span>
                                    )}
                                    <span className={item.passed ? 'text-stone-700' : 'text-stone-900 font-medium'}>
                                        {item.label}
                                    </span>
                                </div>

                                {!item.passed && (
                                    <button
                                        onClick={() => navigateToPage(item.page)}
                                        className="flex items-center gap-1.5 text-sm text-terracotta hover:text-terracotta-dark transition-colors"
                                    >
                                        <Icon className="w-4 h-4" />
                                        Complete
                                        <ArrowRight className="w-3 h-3" />
                                    </button>
                                )}
                            </div>
                        );
                    })}
                </div>
            </div>

            {/* Blocking Issues */}
            {missingItems.length > 0 && (
                <div className="bg-amber-50 border border-amber-200 rounded-xl p-6 mb-8">
                    <h3 className="font-medium text-amber-800 mb-3 flex items-center gap-2">
                        <AlertCircle className="w-5 h-5" />
                        Action Required
                    </h3>
                    <ul className="space-y-2">
                        {missingItems.map((item) => (
                            <li key={item.key} className="flex items-start justify-between gap-4 text-amber-700">
                                <div className="flex items-start gap-2">
                                    <span className="text-amber-400 mt-1">•</span>
                                    <div>
                                        <div className="font-medium text-amber-800">{item.label}</div>
                                        <div className="text-sm text-amber-700">{item.advice}</div>
                                    </div>
                                </div>
                                <button
                                    onClick={() => navigateToPage(item.page)}
                                    className="shrink-0 flex items-center gap-1.5 text-sm text-terracotta hover:text-terracotta-dark transition-colors"
                                >
                                    Fix now
                                    <ArrowRight className="w-3 h-3" />
                                </button>
                            </li>
                        ))}
                    </ul>
                </div>
            )}

            {/* Actions */}
            <div className="flex flex-col sm:flex-row gap-4">
                {/* Create New Version */}
                <button
                    onClick={() => navigate('/mission/new')}
                    className="flex-1 flex items-center justify-center gap-2 px-6 py-4 bg-white border border-stone-200 text-stone-700 rounded-xl hover:bg-stone-50 transition-colors"
                >
                    <RefreshCw className="w-5 h-5" />
                    Create New Version
                </button>

                {/* Seal & Archive */}
                <button
                    onClick={handleSeal}
                    disabled={!isReady || isSealing}
                    className={`flex-1 flex items-center justify-center gap-2 px-6 py-4 rounded-xl font-medium transition-all ${isReady
                        ? 'bg-terracotta hover:bg-terracotta-dark text-white shadow-lg shadow-terracotta/20 hover:scale-[1.02]'
                        : 'bg-stone-200 text-stone-400 cursor-not-allowed'
                        }`}
                >
                    {isSealing ? (
                        <>
                            <Loader2 className="w-5 h-5 animate-spin" />
                            Sealing...
                        </>
                    ) : (
                        <>
                            <Archive className="w-5 h-5" />
                            Seal & Archive
                        </>
                    )}
                </button>
            </div>

            {/* Error Message */}
            {sealError && (
                <div className="mt-4 p-4 bg-red-50 border border-red-200 rounded-lg text-red-700 text-center">
                    {sealError}
                </div>
            )}

            {/* Guidance */}
            <div className="mt-8 text-center">
                <p className="text-sm text-stone-400">
                    {isReady
                        ? 'Your craft is ready for the collection. Sealing will archive this version permanently.'
                        : 'Complete the checklist items above to unlock the seal.'
                    }
                </p>
            </div>
        </div>
    );
}
