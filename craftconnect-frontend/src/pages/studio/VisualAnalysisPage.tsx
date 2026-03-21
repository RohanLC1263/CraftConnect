"use client"

import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { useStudio } from '@/contexts/StudioContext'
import { formatCraftClassName } from '@/lib/craft-display'
import { Sparkles, CheckCircle2, Loader2, Mic } from 'lucide-react'

export default function VisualAnalysisPage() {
    const {
        missionReport,
        imageUrl,
        qualityReport,
        loading,
        setActivePage
    } = useStudio()
    const { t, i18n } = useTranslation()

    const [imageLoaded, setImageLoaded] = useState(false)
    const [imageError, setImageError] = useState(false)

    useEffect(() => {
        if (imageUrl) {
            setImageLoaded(false)
            setImageError(false)
        }
    }, [imageUrl])

    useEffect(() => {
        setActivePage('analysis')
    }, [setActivePage])

    if (loading) {
        return (
            <div className="min-h-[60vh] flex flex-col items-center justify-center gap-4">
                <Loader2 className="w-8 h-8 text-terracotta animate-spin" />
                <p className="text-stone-500 font-light">{t('analysis.loading.examining')}</p>
            </div>
        )
    }

    if (!missionReport && !loading) {
        return (
            <div className="min-h-[60vh] flex flex-col items-center justify-center gap-4">
                <Loader2 className="w-8 h-8 text-terracotta animate-spin" />
                <p className="text-stone-500 font-light">{t('analysis.loading.examining')}</p>
            </div>
        )
    }

    const isAnalyzing = !missionReport || ['IN_PROGRESS', 'PENDING', 'PROCESSING'].includes(missionReport.status?.toUpperCase() || '')
    const predictedClass = formatCraftClassName(missionReport?.predicted_class) || t('analysis.detected.unknown_craft')
    const interviewLanguage = i18n.language;
    const lightingQualityKey = (() => {
        switch ((qualityReport?.lighting_quality || '').toUpperCase()) {
            case 'EXCELLENT':
                return 'analysis.quality.value.excellent'
            case 'GOOD':
                return 'analysis.quality.value.good'
            case 'FAIR':
                return 'analysis.quality.value.fair'
            case 'POOR':
                return 'analysis.quality.value.poor'
            default:
                return null
        }
    })()
    
    return (
        <div className="max-w-6xl mx-auto px-4 py-8 animate-fade-up">
            <header className="text-center mb-12">
                <h1 className="text-4xl md:text-5xl font-serif text-midnight-indigo tracking-tight mb-3">
                    {t('analysis.header.title')}
                </h1>
                <p className="text-lg text-stone-500 font-light max-w-2xl mx-auto">
                    {t('analysis.header.subtitle')}
                </p>

                {missionReport && !isAnalyzing && (
                    <div className="inline-flex items-center gap-2 mt-6 px-4 py-2 bg-emerald-50 text-emerald-700 rounded-full">
                        <Sparkles className="w-4 h-4" />
                        <span className="font-medium">
                            {Math.round((missionReport?.confidence_score || 0) * 100)}% {t('analysis.header.confidence')}
                        </span>
                    </div>
                )}
            </header>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 lg:gap-12">
                <div className="relative">
                    <div className="aspect-square bg-stone-100 rounded-xl overflow-hidden shadow-lg">
                        {imageUrl ? (
                            <>
                                {!imageLoaded && !imageError && (
                                    <div className="absolute inset-0 flex items-center justify-center bg-stone-100 z-10">
                                        <Loader2 className="w-8 h-8 text-terracotta animate-spin" />
                                    </div>
                                )}
                                {imageError && (
                                    <div className="w-full h-full flex items-center justify-center text-stone-400">
                                        {t('analysis.image.error')}
                                    </div>
                                )}
                                <img
                                    key={imageUrl}
                                    src={imageUrl}
                                    alt={t('analysis.image.alt')}
                                    className={`w-full h-full object-contain transition-opacity duration-300 ${isAnalyzing ? 'opacity-75' : ''} ${imageLoaded ? 'opacity-100' : 'opacity-0'}`}
                                    onLoad={() => setImageLoaded(true)}
                                    onError={() => {
                                        console.error('Failed to load image:', imageUrl)
                                        setImageError(true)
                                    }}
                                />
                            </>
                        ) : (
                            <div className="w-full h-full flex items-center justify-center text-stone-400">
                                <Loader2 className="w-6 h-6 animate-spin mr-2" />
                                {t('analysis.image.loading')}
                            </div>
                        )}

                        {isAnalyzing && (
                            <div className="absolute inset-0 bg-white/60 backdrop-blur-sm flex flex-col items-center justify-center gap-4">
                                <div className="w-16 h-16 border-4 border-terracotta border-t-transparent rounded-full animate-spin" />
                                <p className="text-midnight-indigo font-serif text-lg">{t('analysis.overlay.analyzing')}</p>
                            </div>
                        )}
                    </div>
                </div>

                <div className="space-y-6">
                    <div className="bg-white rounded-xl border border-stone-200 p-6 shadow-sm">
                        <h3 className="text-sm font-medium text-stone-400 uppercase tracking-wider mb-3">
                            {t('analysis.detected.title')}
                        </h3>
                        {missionReport && !isAnalyzing ? (
                            <div className="space-y-4">
                                <div className="flex items-center justify-between">
                                    <span className="text-2xl font-serif font-bold text-[#1f3b73]">
                                        {predictedClass}
                                    </span>
                                    {missionReport?.decision_type === 'AUTO_ACCEPT' && (
                                        <span className="flex items-center gap-1 text-sm text-emerald-600 bg-emerald-50 px-3 py-1 rounded-full">
                                            <CheckCircle2 className="w-4 h-4" />
                                            {t('analysis.detected.verified')}
                                        </span>
                                    )}
                                </div>
                                <p className="text-stone-500 font-light">
                                    {i18n.language.toLowerCase().startsWith('kn') ? (
                                        <>
                                            {t('analysis.detected.description_before_craft')}
                                            {' '}
                                            <span className="font-bold uppercase tracking-wide text-[#1f3b73]">{predictedClass}</span>
                                            {' '}
                                            {t('analysis.detected.description_after_craft')}
                                        </>
                                    ) : (
                                        <>
                                            {t('analysis.detected.description_prefix')}
                                            {' '}
                                            <span className="font-bold uppercase tracking-wide text-[#1f3b73]">{predictedClass}</span>
                                            {' '}
                                            {t('analysis.detected.description_suffix')}
                                        </>
                                    )}
                                </p>
                            </div>
                        ) : (
                            <div className="animate-pulse space-y-3">
                                <div className="h-8 bg-stone-200 rounded w-3/4" />
                                <div className="h-4 bg-stone-100 rounded w-full" />
                            </div>
                        )}
                    </div>

                    {qualityReport && (
                        <div className="bg-white rounded-xl border border-stone-200 p-6 shadow-sm">
                            <h3 className="text-sm font-medium text-stone-400 uppercase tracking-wider mb-3">
                                {t('analysis.quality.title')}
                            </h3>
                            <div className="space-y-4">
                                <div className="flex items-center justify-between">
                                    <span className="text-stone-600">{t('analysis.quality.overall')}</span>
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

                                <div className="flex items-center justify-between">
                                    <span className="text-stone-600">{t('analysis.quality.lighting')}</span>
                                    <span className={`font-medium ${qualityReport.lighting_quality === 'EXCELLENT' || qualityReport.lighting_quality === 'GOOD'
                                        ? 'text-emerald-600'
                                        : qualityReport.lighting_quality === 'FAIR'
                                            ? 'text-amber-600'
                                            : 'text-stone-600'
                                        }`}>
                                        {lightingQualityKey ? t(lightingQualityKey) : qualityReport.lighting_quality}
                                    </span>
                                </div>

                                {qualityReport.composition && (
                                    <div className="flex items-center justify-between">
                                        <span className="text-stone-600">{t('analysis.quality.composition')}</span>
                                        <span className="font-medium text-stone-700 capitalize">
                                            {qualityReport.composition.framing || t('analysis.quality.centered')}
                                        </span>
                                    </div>
                                )}
                            </div>
                        </div>
                    )}
                </div>
            </div>

            {missionReport && !isAnalyzing && (
                <div className="mt-12 bg-gradient-to-br from-orange-50 to-amber-50 rounded-2xl p-8 border border-orange-100 shadow-sm animate-fade-up">
                    <div className="flex flex-col md:flex-row items-center justify-between gap-8">
                        <div className="flex-1 text-center md:text-left">
                            <h2 className="text-2xl font-serif text-midnight-indigo mb-2">
                                {t('analysis.interview.title')}
                            </h2>
                            <p className="text-stone-600 mb-4">
                                {t('analysis.interview.subtitle')}
                            </p>
                            <div className="flex flex-wrap gap-2 justify-center md:justify-start">
                                <span className="px-3 py-1 bg-white rounded-full text-xs font-medium text-stone-500 border border-stone-200">
                                    {t('analysis.interview.chip_voice')}
                                </span>
                                <span className="px-3 py-1 bg-white rounded-full text-xs font-medium text-stone-500 border border-stone-200">
                                    {t('analysis.interview.chip_questions')}
                                </span>
                                <span className="px-3 py-1 bg-white rounded-full text-xs font-medium text-stone-500 border border-stone-200">
                                    {t('analysis.interview.chip_duration')}
                                </span>
                            </div>
                        </div>
                        <div className="flex w-full md:w-auto">
                            <a
                                href={`/studio/${missionReport?.mission_id || 'unknown'}/interview?language=${interviewLanguage}`}
                                className="flex items-center justify-center gap-3 px-6 py-4 bg-orange-600 text-white rounded-xl font-medium hover:bg-orange-700 transition-colors shadow-md hover:shadow-lg transform hover:-translate-y-0.5 transition-all min-w-[220px] w-full"
                            >
                                <Mic className="w-5 h-5 flex-shrink-0" />
                                <span className="font-bold text-base whitespace-nowrap">{t('analysis.interview.start')}</span>
                            </a>
                        </div>
                    </div>
                </div>
            )}
        </div>
    )
}



