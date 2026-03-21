import type { Lang } from '../steps'
import { pick } from '../localize'

const copy = {
    title: {
        en: 'Private Collection',
        hi: 'निजी संग्रह',
        kn: 'ಖಾಸಗಿ ಸಂಗ್ರಹ',
    },
    subtitle: {
        en: 'A curated archive of sealed craft entries',
        hi: 'सील की गई शिल्प प्रविष्टियों का संकलित संग्रह',
        kn: 'ಮುದ್ರಿತ ಕರಕುಶಲ ದಾಖಲೆಗಳ ಆಯ್ದ ಸಂಗ್ರಹ',
    },
    deleteAll: {
        en: 'Delete All',
        hi: 'सभी हटाएं',
        kn: 'ಎಲ್ಲವನ್ನೂ ಅಳಿಸಿ',
    },
    sealed: {
        en: 'Sealed',
        hi: 'सील किया गया',
        kn: 'ಮುದ್ರಿತ',
    },
    today: {
        en: 'Cataloged today',
        hi: 'आज सूचीबद्ध',
        kn: 'ಇಂದು ದಾಖಲಿಸಲಾಗಿದೆ',
    },
    openReport: {
        en: 'Open Report',
        hi: 'रिपोर्ट खोलें',
        kn: 'ವರದಿಯನ್ನು ತೆರೆಯಿರಿ',
    },
    lastWeek: {
        en: 'Cataloged last week',
        hi: 'पिछले सप्ताह सूचीबद्ध',
        kn: 'ಕಳೆದ ವಾರ ದಾಖಲಿಸಲಾಗಿದೆ',
    },
    lastMonth: {
        en: 'Cataloged last month',
        hi: 'पिछले महीने सूचीबद्ध',
        kn: 'ಕಳೆದ ತಿಂಗಳು ದಾಖಲಿಸಲಾಗಿದೆ',
    },
} as const

export function CollectionScreen({ lang }: { lang: Lang }) {
    return (
        <div className="w-full h-full bg-canvas px-10 py-8 font-sans overflow-y-auto">
            <div className="flex justify-between items-center w-full mb-10">
                <div>
                    <h1 className="text-4xl font-serif text-midnight-indigo tracking-tight font-medium mb-2">{pick(lang, copy.title)}</h1>
                    <p className="text-muted-foreground">{pick(lang, copy.subtitle)}</p>
                </div>
                <button className="rounded-full px-6 py-3 border border-stone-200 bg-white text-stone-600 shadow-sm">
                    {pick(lang, copy.deleteAll)}
                </button>
            </div>

            <div className="grid grid-cols-3 gap-6">
                <div
                    id="sim-btn-mission-card"
                    data-tutorial-target="sim-btn-mission-card"
                    className="bg-white rounded-xl shadow-md border border-[#D4A843]/40 overflow-hidden flex flex-col min-h-[340px] cursor-pointer group hover:shadow-lg transition-all"
                >
                    <div className="h-52 bg-gradient-to-br from-amber-100 to-orange-50 relative">
                        <div className="absolute top-3 right-3 bg-white/90 backdrop-blur-sm px-2.5 py-1 rounded-full text-[10px] font-bold text-terracotta uppercase tracking-wider shadow-sm border border-stone-100">
                            {pick(lang, copy.sealed)}
                        </div>
                    </div>
                    <div className="p-5 flex-1 flex flex-col justify-between">
                        <div>
                            <h3 className="font-serif text-xl text-midnight-indigo leading-snug">Pichwai Painting</h3>
                            <p className="text-xs text-muted-foreground mt-1">{pick(lang, copy.today)}</p>
                        </div>
                        <div className="flex items-center justify-between mt-4 pt-3 border-t border-stone-100">
                            <span className="text-sm font-semibold text-midnight-indigo">Entry #001</span>
                            <span className="text-xs text-stone-400 bg-stone-50 px-2 py-1 rounded-md">{pick(lang, copy.openReport)}</span>
                        </div>
                    </div>
                </div>

                <div className="bg-white rounded-xl shadow-sm border border-stone-200 overflow-hidden flex flex-col min-h-[340px] opacity-80">
                    <div className="h-52 bg-gradient-to-br from-sky-100 to-cyan-50"></div>
                    <div className="p-5 flex-1 flex flex-col justify-between">
                        <div>
                            <h3 className="font-serif text-xl text-midnight-indigo leading-snug">Blue Pottery Vase</h3>
                            <p className="text-xs text-muted-foreground mt-1">{pick(lang, copy.lastWeek)}</p>
                        </div>
                    </div>
                </div>

                <div className="bg-white rounded-xl shadow-sm border border-stone-200 overflow-hidden flex flex-col min-h-[340px] opacity-80">
                    <div className="h-52 bg-gradient-to-br from-emerald-100 to-lime-50"></div>
                    <div className="p-5 flex-1 flex flex-col justify-between">
                        <div>
                            <h3 className="font-serif text-xl text-midnight-indigo leading-snug">Sandalwood Elephant</h3>
                            <p className="text-xs text-muted-foreground mt-1">{pick(lang, copy.lastMonth)}</p>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    )
}
