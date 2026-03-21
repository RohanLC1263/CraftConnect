import { useState, useRef } from 'react'
import { Link } from 'react-router-dom'
import { Sparkles, ArrowRight, RotateCcw } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { STEPS } from '../tutorial/steps'
import type { Lang } from '../tutorial/steps'
import { TutorialSimulator } from '../tutorial/TutorialSimulator'
import { TutorialEngine } from '../tutorial/TutorialEngine'
import { pick } from '../tutorial/localize'

const copy = {
    badge: {
        en: 'Interactive Tutorial Flow',
        hi: 'इंटरैक्टिव ट्यूटोरियल प्रवाह',
        kn: 'ಪರಸ್ಪರ ಕ್ರಿಯಾತ್ಮಕ ಟ್ಯುಟೋರಿಯಲ್ ಪ್ರವಾಹ',
    },
    title: {
        en: 'Walk Through CraftConnect Like a Real User',
        hi: 'CraftConnect को एक वास्तविक उपयोगकर्ता की तरह देखें',
        kn: 'CraftConnect ಅನ್ನು ನಿಜವಾದ ಬಳಕೆದಾರರಂತೆ ಅನುಭವಿಸಿ',
    },
    subtitle: {
        en: 'This tutorial follows the actual frontend journey from sign up to studio, upload, analysis, interview, draft, review, private collection, report, and conversation assistant.',
        hi: 'यह ट्यूटोरियल साइन अप से स्टूडियो, अपलोड, विश्लेषण, इंटरव्यू, ड्राफ्ट, रिव्यू, निजी संग्रह, रिपोर्ट और संवाद सहायक तक की वास्तविक फ्रंटएंड यात्रा दिखाता है।',
        kn: 'ಈ ಟ್ಯುಟೋರಿಯಲ್ ಸೈನ್ ಅಪ್‌ನಿಂದ ಸ್ಟುಡಿಯೊ, ಅಪ್‌ಲೋಡ್, ವಿಶ್ಲೇಷಣೆ, ಸಂದರ್ಶನ, ಕರಡು, ಪರಿಶೀಲನೆ, ಖಾಸಗಿ ಸಂಗ್ರಹ, ವರದಿ ಮತ್ತು ಸಂಭಾಷಣೆ ಸಹಾಯಕದವರೆಗಿನ ನೈಜ ಫ್ರಂಟ್‌ಎಂಡ್ ಪ್ರಯಾಣವನ್ನು ತೋರಿಸುತ್ತದೆ.',
    },
    step: {
        en: 'Step',
        hi: 'चरण',
        kn: 'ಹಂತ',
    },
    of: {
        en: 'of',
        hi: 'में से',
        kn: 'ರಲ್ಲಿ',
    },
    completeTitle: {
        en: 'You have completed the full frontend journey',
        hi: 'आपने पूरा फ्रंटएंड सफर पूरा कर लिया है',
        kn: 'ನೀವು ಸಂಪೂರ್ಣ ಫ್ರಂಟ್‌ಎಂಡ್ ಪ್ರಯಾಣವನ್ನು ಪೂರ್ಣಗೊಳಿಸಿದ್ದೀರಿ',
    },
    completeBody: {
        en: 'The tutorial has walked through the same CraftConnect flow an artisan experiences across the product.',
        hi: 'यह ट्यूटोरियल उसी CraftConnect प्रवाह से गुज़रा है जिसे एक कारीगर उत्पाद में अनुभव करता है।',
        kn: 'ಈ ಟ್ಯುಟೋರಿಯಲ್ ಕರಕುಶಲಕರನು ಉತ್ಪನ್ನದಲ್ಲಿ ಅನುಭವಿಸುವ ಅದೇ CraftConnect ಪ್ರವಾಹವನ್ನು ತೋರಿಸಿದೆ.',
    },
    openStudio: {
        en: 'Open Studio',
        hi: 'स्टूडियो खोलें',
        kn: 'ಸ್ಟುಡಿಯೊ ತೆರೆಯಿರಿ',
    },
    watchAgain: {
        en: 'Watch Again',
        hi: 'फिर से देखें',
        kn: 'ಮತ್ತೆ ನೋಡಿ',
    },
} as const

function resolveTutorialLang(language: string): Lang {
    const base = language.toLowerCase().split('-')[0]
    if (base === 'hi' || base === 'kn') return base
    return 'en'
}

export function SellingYourWork(_props?: { catalogEntries?: unknown }) {
    const [cur, setCur] = useState(0)
    const [scale, setScale] = useState(1)
    const [finished, setFinished] = useState(false)
    const { i18n } = useTranslation()

    const lang = resolveTutorialLang(i18n.language)
    const simInnerRef = useRef<HTMLDivElement>(null)

    const handleStepComplete = () => {
        if (cur + 1 >= STEPS.length) {
            setFinished(true)
        } else {
            setCur((prev) => prev + 1)
        }
    }

    const currentStep = STEPS[cur]

    return (
        <div className="w-full h-full bg-canvas overflow-y-auto px-8 pt-8 pb-14 font-sans md:px-12 md:pt-8 md:pb-16">
            <div className="mx-auto max-w-6xl">
                <div className="mb-8 overflow-hidden rounded-[2rem] border border-stone-200 bg-[radial-gradient(circle_at_top_left,_rgba(251,191,36,0.12),_transparent_32%),linear-gradient(135deg,rgba(255,255,255,1),rgba(255,247,237,0.92),rgba(250,250,249,1))] px-6 py-7 shadow-sm md:px-8 md:py-8">
                    <div className="flex flex-col gap-7">
                        <div className="max-w-3xl">
                            <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-amber-100 bg-white/90 px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.18em] text-terracotta shadow-sm">
                                <Sparkles className="h-3.5 w-3.5" />
                                {pick(lang, copy.badge)}
                            </div>
                            <h1 className="mb-3 max-w-2xl font-serif text-4xl font-bold tracking-tight text-midnight-indigo md:text-[2.75rem] md:leading-[1.05]">
                                {pick(lang, copy.title)}
                            </h1>
                            <p className="max-w-2xl text-sm leading-6 text-stone-600 md:text-[15px] md:leading-7">
                                {pick(lang, copy.subtitle)}
                            </p>
                        </div>

                        {!finished && (
                            <div className="rounded-2xl border border-stone-200/80 bg-white/80 px-5 py-4 shadow-sm backdrop-blur-sm">
                                <div className="mb-3 flex flex-col gap-2 text-xs text-stone-500 md:flex-row md:items-center md:justify-between">
                                    <span className="font-medium tracking-[0.14em] uppercase text-stone-400">
                                        {pick(lang, copy.step)} {cur + 1} {pick(lang, copy.of)} {STEPS.length}
                                    </span>
                                    <span className="truncate text-sm font-medium text-midnight-indigo">{currentStep.title[lang]}</span>
                                </div>
                                <div className="mb-4 h-[5px] w-full overflow-hidden rounded-full bg-stone-200">
                                    <div
                                        className="h-full rounded-full bg-gradient-to-r from-terracotta via-orange-500 to-amber-400 transition-all duration-500"
                                        style={{ width: `${((cur + 1) / STEPS.length) * 100}%` }}
                                    />
                                </div>
                                <div className="flex flex-wrap items-center gap-1.5">
                                    {STEPS.map((step, i) => (
                                        <div
                                            key={step.id}
                                            className={`h-2 rounded-full transition-all ${i === cur ? 'w-8 bg-terracotta' : i < cur ? 'w-3 bg-terracotta/40' : 'w-3 bg-stone-200'}`}
                                        />
                                    ))}
                                </div>
                            </div>
                        )}
                    </div>
                </div>

                {!finished ? (
                    <div
                        className="relative w-full overflow-hidden rounded-2xl border border-stone-200 shadow-[0_24px_64px_rgba(0,0,0,0.1),0_4px_16px_rgba(0,0,0,0.06)]"
                        style={{ aspectRatio: '16/10' }}
                    >
                        <TutorialSimulator
                            currentStep={currentStep}
                            lang={lang}
                            scale={scale}
                            setScale={setScale}
                            simInnerRef={simInnerRef as React.RefObject<HTMLDivElement>}
                        />

                        <TutorialEngine
                            step={currentStep}
                            stepIndex={cur}
                            totalSteps={STEPS.length}
                            scale={scale}
                            simInnerRef={simInnerRef as React.RefObject<HTMLDivElement>}
                            lang={lang}
                            onStepComplete={handleStepComplete}
                        />
                    </div>
                ) : (
                    <div className="mx-auto mt-7 flex max-w-3xl flex-col items-center rounded-3xl border border-stone-200 bg-white p-10 text-center shadow-sm md:p-12">
                        <div className="mb-6 rounded-full bg-amber-50 p-5 text-[#D4A843]">
                            <Sparkles className="h-10 w-10" />
                        </div>
                        <h2 className="mb-3 font-serif text-3xl font-bold text-midnight-indigo">{pick(lang, copy.completeTitle)}</h2>
                        <p className="mb-10 max-w-md text-muted-foreground">
                            {pick(lang, copy.completeBody)}
                        </p>

                        <div className="flex flex-col items-center gap-3 sm:flex-row sm:gap-4">
                            <Link
                                to="/studio"
                                className="flex items-center gap-2 rounded-xl bg-terracotta px-8 py-3.5 font-medium text-white shadow-sm transition-colors hover:bg-orange-700"
                            >
                                {pick(lang, copy.openStudio)} <ArrowRight className="h-4 w-4" />
                            </Link>
                            <button
                                onClick={() => {
                                    setCur(0)
                                    setFinished(false)
                                }}
                                className="flex items-center gap-2 rounded-xl border border-stone-200 bg-stone-100 px-6 py-3.5 font-medium text-midnight-indigo transition-colors hover:bg-stone-200"
                            >
                                <RotateCcw className="h-4 w-4" /> {pick(lang, copy.watchAgain)}
                            </button>
                        </div>
                    </div>
                )}
            </div>
        </div>
    )
}


