import type { Lang } from '../steps'
import { pick } from '../localize'

const copy = {
    title: {
        en: "Curator's Seal",
        hi: 'क्यूरेटर की मुहर',
        kn: 'ಕ್ಯುರೇಟರ್ ಮುದ್ರೆ',
    },
    subtitle: {
        en: 'Final review before public exhibition. This is where craft becomes catalog.',
        hi: 'सार्वजनिक प्रस्तुति से पहले अंतिम समीक्षा। यहीं शिल्प सूचीबद्ध धरोहर बनता है।',
        kn: 'ಸಾರ್ವಜನಿಕ ಪ್ರದರ್ಶನದ ಮುನ್ನದ ಅಂತಿಮ ಪರಿಶೀಲನೆ. ಇಲ್ಲಿ ಕರಕುಶಲವು ದಾಖಲೆಯಾಗಿ ರೂಪುಗೊಳ್ಳುತ್ತದೆ.',
    },
    ready: {
        en: 'Ready to Seal',
        hi: 'सील करने के लिए तैयार',
        kn: 'ಮುದ್ರಿಸಲು ಸಿದ್ಧ',
    },
    requirements: {
        en: '3 of 3 requirements complete',
        hi: '3 में से 3 आवश्यकताएँ पूर्ण',
        kn: '3ರಲ್ಲಿ 3 ಅವಶ್ಯಕತೆಗಳು ಪೂರ್ಣ',
    },
    checklist: {
        en: 'Readiness Checklist',
        hi: 'तैयारी सूची',
        kn: 'ಸಿದ್ಧತಾ ಪಟ್ಟಿ',
    },
    image: {
        en: 'Image Quality',
        hi: 'छवि गुणवत्ता',
        kn: 'ಚಿತ್ರದ ಗುಣಮಟ್ಟ',
    },
    identity: {
        en: 'Craft Identity Verified',
        hi: 'शिल्प पहचान सत्यापित',
        kn: 'ಕರಕುಶಲ ಗುರುತು ದೃಢೀಕೃತ',
    },
    listing: {
        en: 'Listing Content Complete',
        hi: 'लिस्टिंग सामग्री पूर्ण',
        kn: 'ಪಟ್ಟಿ ವಿಷಯ ಪೂರ್ಣ',
    },
    complete: {
        en: 'Complete',
        hi: 'पूर्ण',
        kn: 'ಪೂರ್ಣ',
    },
    newVersion: {
        en: 'Create New Version',
        hi: 'नया संस्करण बनाएं',
        kn: 'ಹೊಸ ಆವೃತ್ತಿ ರಚಿಸಿ',
    },
    seal: {
        en: 'Seal and Archive',
        hi: 'सील और संग्रहित करें',
        kn: 'ಮುದ್ರಿಸಿ ಮತ್ತು ಸಂಗ್ರಹಿಸಿ',
    },
} as const

export function ReviewScreen({ lang }: { lang: Lang }) {
    const items = [pick(lang, copy.image), pick(lang, copy.identity), pick(lang, copy.listing)]

    return (
        <div className="w-full h-full bg-canvas px-10 py-8 font-sans">
            <div className="max-w-3xl mx-auto">
                <header className="text-center mb-12">
                    <h1 className="text-5xl font-serif text-midnight-indigo tracking-tight mb-3">{pick(lang, copy.title)}</h1>
                    <p className="text-lg text-stone-500 font-light max-w-2xl mx-auto">
                        {pick(lang, copy.subtitle)}
                    </p>
                </header>

                <div className="rounded-2xl p-8 mb-8 text-center bg-gradient-to-br from-emerald-50 to-emerald-100/50 border border-emerald-200">
                    <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full text-sm font-medium mb-4 bg-emerald-100 text-emerald-700">
                        {pick(lang, copy.ready)}
                    </div>
                    <div className="text-5xl font-serif text-midnight-indigo mb-2">100%</div>
                    <p className="text-stone-500">{pick(lang, copy.requirements)}</p>
                </div>

                <div className="bg-white border border-stone-200 rounded-xl overflow-hidden mb-8">
                    <div className="px-6 py-4 bg-stone-50 border-b border-stone-200">
                        <h3 className="font-medium text-midnight-indigo">{pick(lang, copy.checklist)}</h3>
                    </div>
                    <div className="divide-y divide-stone-100">
                        {items.map((item) => (
                            <div key={item} className="flex items-center justify-between px-6 py-4">
                                <span className="text-stone-700">{item}</span>
                                <span className="text-emerald-600 font-medium">{pick(lang, copy.complete)}</span>
                            </div>
                        ))}
                    </div>
                </div>

                <div className="flex flex-col sm:flex-row gap-4">
                    <button className="flex-1 flex items-center justify-center gap-2 px-6 py-4 bg-white border border-stone-200 text-stone-700 rounded-xl">
                        {pick(lang, copy.newVersion)}
                    </button>
                    <button
                        id="sim-btn-seal"
                        data-tutorial-target="sim-btn-seal"
                        className="flex-1 flex items-center justify-center gap-2 px-6 py-4 rounded-xl font-medium bg-terracotta text-white shadow-lg shadow-terracotta/20 transition-all active:scale-95"
                    >
                        {pick(lang, copy.seal)}
                    </button>
                </div>
            </div>
        </div>
    )
}
