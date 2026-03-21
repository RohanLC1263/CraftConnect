import type { Lang } from '../steps'
import { pick } from '../localize'

const copy = {
    badge: {
        en: 'AI-Generated Working Draft',
        hi: 'एआई द्वारा तैयार कार्यशील ड्राफ्ट',
        kn: 'ಎಐ ಸೃಷ್ಟಿಸಿದ ಕಾರ್ಯ ಕರಡು',
    },
    title: {
        en: 'Draft Listing',
        hi: 'ड्राफ्ट लिस्टिंग',
        kn: 'ಕರಡು ಪಟ್ಟಿ',
    },
    subtitle: {
        en: 'Generated from visual and cultural analysis. Edit freely - every field is yours to customize.',
        hi: 'दृश्य और सांस्कृतिक विश्लेषण से तैयार। इसे अपनी इच्छा के अनुसार संपादित करें।',
        kn: 'ದೃಶ್ಯ ಮತ್ತು ಸಾಂಸ್ಕೃತಿಕ ವಿಶ್ಲೇಷಣೆಯಿಂದ ರಚಿಸಲಾಗಿದೆ. ನಿಮ್ಮ ಇಚ್ಛೆಯಂತೆ ಸಂಪಾದಿಸಿ.',
    },
    regenerate: {
        en: 'Regenerate Draft',
        hi: 'ड्राफ्ट फिर से बनाएं',
        kn: 'ಕರಡನ್ನು ಮತ್ತೆ ರಚಿಸಿ',
    },
    productTitle: {
        en: 'Product Title',
        hi: 'उत्पाद शीर्षक',
        kn: 'ಉತ್ಪನ್ನ ಶೀರ್ಷಿಕೆ',
    },
    shortDescription: {
        en: 'Short Description',
        hi: 'संक्षिप्त विवरण',
        kn: 'ಸಂಕ್ಷಿಪ್ತ ವಿವರಣೆ',
    },
    fullDescription: {
        en: 'Full Description',
        hi: 'पूरा विवरण',
        kn: 'ಪೂರ್ಣ ವಿವರಣೆ',
    },
    tags: {
        en: 'Tags',
        hi: 'टैग',
        kn: 'ಟ್ಯಾಗ್‌ಗಳು',
    },
    autosave: {
        en: 'Changes are saved automatically',
        hi: 'परिवर्तन अपने आप सहेजे जाते हैं',
        kn: 'ಬದಲಾವಣೆಗಳು ಸ್ವಯಂಚಾಲಿತವಾಗಿ ಉಳಿಯುತ್ತವೆ',
    },
    review: {
        en: 'Go to Review',
        hi: 'समीक्षा पर जाएं',
        kn: 'ಪರಿಶೀಲನೆಗೆ ಹೋಗಿ',
    },
} as const

export function DraftScreen({ lang }: { lang: Lang }) {
    return (
        <div className="w-full h-full bg-canvas px-10 py-6 font-sans overflow-hidden">
            <div className="max-w-4xl mx-auto h-full flex flex-col">
                <header className="text-center mb-6">
                    <div className="inline-flex items-center gap-2 px-4 py-2 bg-amber-100/70 text-terracotta rounded-full mb-4 text-sm font-medium">
                        {pick(lang, copy.badge)}
                    </div>
                    <h1 className="text-4xl md:text-5xl font-serif text-midnight-indigo tracking-tight mb-3">{pick(lang, copy.title)}</h1>
                    <p className="text-lg text-stone-500 font-light max-w-2xl mx-auto mb-4">
                        {pick(lang, copy.subtitle)}
                    </p>
                    <div className="flex justify-center mt-4">
                        <button className="flex items-center gap-2 px-4 py-2 bg-turmeric hover:bg-turmeric/90 text-white font-medium rounded-full shadow-sm transition-all text-sm">
                            {pick(lang, copy.regenerate)}
                        </button>
                    </div>
                </header>

                <div className="flex-1 min-h-0 bg-white border border-stone-200 rounded-2xl p-6 shadow-sm flex flex-col">
                    <div className="space-y-5 flex-1 min-h-0 overflow-hidden">
                        <div className="space-y-2">
                            <label className="block text-sm font-medium text-stone-700">{pick(lang, copy.productTitle)}</label>
                            <div className="w-full px-4 py-3 bg-white border border-stone-200 rounded-lg text-lg text-midnight-indigo">
                                Hand-Painted Pichwai Miniature - Shrinathji Desktop Decor
                            </div>
                        </div>

                        <div className="space-y-2">
                            <label className="block text-sm font-medium text-stone-700">{pick(lang, copy.shortDescription)}</label>
                            <div className="w-full px-4 py-3 bg-white border border-stone-200 rounded-lg text-midnight-indigo">
                                Traditional Nathdwara Pichwai with natural pigments and gold foil accents.
                            </div>
                        </div>

                        <div className="space-y-2">
                            <label className="block text-sm font-medium text-stone-700">{pick(lang, copy.fullDescription)}</label>
                            <div className="w-full px-4 py-4 bg-amber-50/50 border-l-4 border-l-turmeric border border-stone-200 rounded-lg text-midnight-indigo leading-7 min-h-[160px]">
                                This genuine Pichwai painting from Nathdwara, Rajasthan, depicts Lord Shrinathji with intricate detailing. It combines hand-spun cotton cloth, natural stone pigments, and real gold foil for devotional richness and visual depth.
                            </div>
                        </div>

                        <div className="space-y-2">
                            <label className="block text-sm font-medium text-stone-700">{pick(lang, copy.tags)}</label>
                            <div className="flex flex-wrap gap-2">
                                {['pichwai', 'rajasthan-art', 'hand-painted', 'gold-foil'].map((tag) => (
                                    <span key={tag} className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-stone-100 text-stone-700 rounded-full text-sm">
                                        #{tag}
                                    </span>
                                ))}
                            </div>
                        </div>
                    </div>

                    <div className="mt-6 pt-5 border-t border-stone-100 flex items-center justify-between shrink-0">
                        <div className="text-sm text-stone-400">{pick(lang, copy.autosave)}</div>
                        <button
                            id="sim-btn-go-to-review"
                            data-tutorial-target="sim-btn-go-to-review"
                            className="px-8 py-3 bg-midnight-indigo text-white rounded-lg font-medium shadow-sm transition-transform active:scale-95"
                        >
                            {pick(lang, copy.review)}
                        </button>
                    </div>
                </div>
            </div>
        </div>
    )
}
