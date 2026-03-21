import type { Lang } from '../steps'
import { pick } from '../localize'

const copy = {
    title: {
        en: 'Visual Analysis',
        hi: 'दृश्य विश्लेषण',
        kn: 'ದೃಶ್ಯ ವಿಶ್ಲೇಷಣೆ',
    },
    subtitle: {
        en: 'Your craft has been examined through visual inspection and cultural pattern recognition.',
        hi: 'आपकी कला की दृश्य जांच और सांस्कृतिक पैटर्न पहचान के साथ समीक्षा की गई है।',
        kn: 'ನಿಮ್ಮ ಕೃತಿಯನ್ನು ದೃಶ್ಯ ಪರಿಶೀಲನೆ ಮತ್ತು ಸಾಂಸ್ಕೃತಿಕ ಮಾದರಿ ಗುರುತಿಸುವಿಕೆಯ ಮೂಲಕ ಪರಿಶೀಲಿಸಲಾಗಿದೆ.',
    },
    confidence: {
        en: '93% Confidence',
        hi: '93% विश्वास',
        kn: '93% ವಿಶ್ವಾಸ',
    },
    detected: {
        en: 'Detected Craft',
        hi: 'पहचाना गया शिल्प',
        kn: 'ಗುರುತಿಸಲಾದ ಕರಕುಶಲ',
    },
    verified: {
        en: 'Verified',
        hi: 'सत्यापित',
        kn: 'ದೃಢೀಕೃತ',
    },
    descBefore: {
        en: 'Visual motifs and artistic details match traditional',
        hi: 'दृश्य रूपांकनों और कलात्मक तत्व पारंपरिक',
        kn: 'ದೃಶ್ಯ ಮಾದರಿಗಳು ಮತ್ತು ಕಲಾತ್ಮಕ ಅಂಶಗಳು ಸಾಂಪ್ರದಾಯಿಕ',
    },
    descAfter: {
        en: 'craftsmanship characteristics.',
        hi: 'शिल्प विशेषताओं से मेल खाते हैं।',
        kn: 'ಕರಕುಶಲ ಲಕ್ಷಣಗಳನ್ನು ತೋರಿಸುತ್ತವೆ.',
    },
    quality: {
        en: 'Image Quality',
        hi: 'छवि गुणवत्ता',
        kn: 'ಚಿತ್ರದ ಗುಣಮಟ್ಟ',
    },
    overall: {
        en: 'Overall Quality',
        hi: 'कुल गुणवत्ता',
        kn: 'ಒಟ್ಟಾರೆ ಗುಣಮಟ್ಟ',
    },
    lighting: {
        en: 'Lighting',
        hi: 'प्रकाश',
        kn: 'ಬೆಳಕು',
    },
    good: {
        en: 'GOOD',
        hi: 'अच्छा',
        kn: 'ಉತ್ತಮ',
    },
    storyTitle: {
        en: 'Share your story with us',
        hi: 'अपनी कहानी हमारे साथ साझा करें',
        kn: 'ನಿಮ್ಮ ಕಥೆಯನ್ನು ನಮ್ಮೊಂದಿಗೆ ಹಂಚಿಕೊಳ್ಳಿ',
    },
    storySubtitle: {
        en: "Visual analysis is complete. Continue with the interview so the listing can reflect the artisan's own voice.",
        hi: 'दृश्य विश्लेषण पूरा हो गया है। अब इंटरव्यू जारी रखें ताकि लिस्टिंग में कारीगर की अपनी आवाज़ झलके।',
        kn: 'ದೃಶ್ಯ ವಿಶ್ಲೇಷಣೆ ಪೂರ್ಣಗೊಂಡಿದೆ. ಈಗ ಸಂದರ್ಶನ ಮುಂದುವರಿಸಿ, ಹಾಗಾಗಿ ಪಟ್ಟಿಯಲ್ಲಿ ಕರಕುಶಲಕರ ಸ್ವಂತ ಧ್ವನಿ ಪ್ರತಿಫಲಿಸಲಿ.',
    },
    startInterview: {
        en: 'Start Interview',
        hi: 'इंटरव्यू शुरू करें',
        kn: 'ಸಂದರ್ಶನ ಆರಂಭಿಸಿ',
    },
} as const

export function AnalysisScreen({ lang }: { lang: Lang }) {
    return (
        <div className="w-full h-full bg-canvas px-12 py-10 font-sans flex flex-col">
            <header className="text-center mb-10">
                <h1 className="text-5xl font-serif text-midnight-indigo tracking-tight mb-3">{pick(lang, copy.title)}</h1>
                <p className="text-lg text-stone-500 font-light max-w-2xl mx-auto">
                    {pick(lang, copy.subtitle)}
                </p>
                <div className="inline-flex items-center gap-2 mt-6 px-4 py-2 bg-emerald-50 text-emerald-700 rounded-full">
                    <span className="font-medium">{pick(lang, copy.confidence)}</span>
                </div>
            </header>

            <div className="grid grid-cols-2 gap-10 flex-1">
                <div className="bg-white rounded-xl overflow-hidden shadow-lg border border-stone-200">
                    <div className="w-full h-full bg-gradient-to-br from-orange-100 via-amber-50 to-stone-100"></div>
                </div>

                <div className="space-y-6">
                    <div className="bg-white rounded-xl border border-stone-200 p-6 shadow-sm">
                        <h3 className="text-sm font-medium text-stone-400 uppercase tracking-wider mb-3">{pick(lang, copy.detected)}</h3>
                        <div className="flex items-center justify-between mb-4">
                            <span className="text-2xl font-serif font-bold text-[#1f3b73]">PICHWAI</span>
                            <span className="flex items-center gap-1 text-sm text-emerald-600 bg-emerald-50 px-3 py-1 rounded-full">{pick(lang, copy.verified)}</span>
                        </div>
                        <p className="text-stone-500 font-light leading-7">
                            {pick(lang, copy.descBefore)} <span className="font-bold uppercase tracking-wide text-[#1f3b73]">PICHWAI</span> {pick(lang, copy.descAfter)}
                        </p>
                    </div>

                    <div className="bg-white rounded-xl border border-stone-200 p-6 shadow-sm">
                        <h3 className="text-sm font-medium text-stone-400 uppercase tracking-wider mb-3">{pick(lang, copy.quality)}</h3>
                        <div className="space-y-4">
                            <div className="flex items-center justify-between">
                                <span className="text-stone-600">{pick(lang, copy.overall)}</span>
                                <span className="font-medium text-midnight-indigo">91%</span>
                            </div>
                            <div className="h-2 bg-stone-100 rounded-full overflow-hidden">
                                <div className="h-full w-[91%] bg-emerald-500 rounded-full"></div>
                            </div>
                            <div className="flex items-center justify-between">
                                <span className="text-stone-600">{pick(lang, copy.lighting)}</span>
                                <span className="font-medium text-emerald-600">{pick(lang, copy.good)}</span>
                            </div>
                        </div>
                    </div>

                    <div className="bg-gradient-to-br from-orange-50 to-amber-50 rounded-2xl p-6 border border-orange-100 shadow-sm">
                        <h2 className="text-2xl font-serif text-midnight-indigo mb-2">{pick(lang, copy.storyTitle)}</h2>
                        <p className="text-stone-600 mb-5">
                            {pick(lang, copy.storySubtitle)}
                        </p>
                        <button
                            id="sim-btn-start-interview"
                            data-tutorial-target="sim-btn-start-interview"
                            className="px-6 py-4 bg-orange-600 text-white rounded-xl font-medium shadow-md transition-all active:scale-95"
                        >
                            {pick(lang, copy.startInterview)}
                        </button>
                    </div>
                </div>
            </div>
        </div>
    )
}
