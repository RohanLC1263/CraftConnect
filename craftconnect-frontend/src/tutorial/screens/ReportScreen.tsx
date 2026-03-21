import type { Lang } from '../steps'
import { pick } from '../localize'

const copy = {
    title: {
        en: 'Artisan Report',
        hi: 'कारीगर रिपोर्ट',
        kn: 'ಕರಕುಶಲಕರ ವರದಿ',
    },
    generated: {
        en: 'Generated today',
        hi: 'आज तैयार किया गया',
        kn: 'ಇಂದು ರಚಿಸಲಾಗಿದೆ',
    },
    authenticity: {
        en: 'Authenticity',
        hi: 'प्रामाणिकता',
        kn: 'ಪ್ರಾಮಾಣಿಕತೆ',
    },
    value: {
        en: 'Value',
        hi: 'मूल्य',
        kn: 'ಮೌಲ್ಯ',
    },
    materials: {
        en: 'Materials',
        hi: 'सामग्री',
        kn: 'ವಸ್ತುಗಳು',
    },
    artisan: {
        en: 'Artisan',
        hi: 'कारीगर',
        kn: 'ಕರಕುಶಲಕರ',
    },
    download: {
        en: 'Download Report',
        hi: 'रिपोर्ट डाउनलोड करें',
        kn: 'ವರದಿಯನ್ನು ಡೌನ್‌ಲೋಡ್ ಮಾಡಿ',
    },
    whatsapp: {
        en: 'Share to WhatsApp',
        hi: 'व्हाट्सऐप पर साझा करें',
        kn: 'ವಾಟ್ಸಾಪ್‌ಗೆ ಹಂಚಿರಿ',
    },
} as const

export function ReportScreen({ lang }: { lang: Lang }) {
    return (
        <div className="w-full h-full bg-canvas p-10 font-sans flex gap-10 overflow-hidden">
            <div className="w-[380px] flex flex-col gap-6">
                <div>
                    <h1 className="font-serif text-4xl text-midnight-indigo mb-2">{pick(lang, copy.title)}</h1>
                    <p className="text-muted-foreground">{pick(lang, copy.generated)}</p>
                </div>

                <div className="bg-white border border-stone-200 shadow-sm rounded-2xl p-6 relative overflow-hidden">
                    <div className="absolute top-0 right-0 w-32 h-32 bg-amber-50 rounded-bl-[100px] pointer-events-none"></div>

                    <div className="w-20 h-20 bg-gradient-to-br from-amber-100 to-orange-100 rounded-xl flex items-center justify-center text-4xl mb-6 shadow-sm border border-orange-50 relative z-10">
                        <span aria-hidden="true">🖼️</span>
                    </div>

                    <h2 className="font-serif text-2xl text-midnight-indigo mb-1 relative z-10">Pichwai Painting</h2>
                    <p className="text-muted-foreground mb-6 pb-6 border-b border-stone-100 relative z-10">Nathdwara, Rajasthan</p>

                    <div className="grid grid-cols-2 gap-y-6 gap-x-4">
                        <div>
                            <div className="text-xs text-muted-foreground uppercase tracking-wider font-bold mb-1">{pick(lang, copy.authenticity)}</div>
                            <div className="text-xl font-bold text-terracotta">93%</div>
                        </div>
                        <div>
                            <div className="text-xs text-muted-foreground uppercase tracking-wider font-bold mb-1">{pick(lang, copy.value)}</div>
                            <div className="text-xl font-bold text-midnight-indigo">₹4,500</div>
                        </div>
                        <div>
                            <div className="text-xs text-muted-foreground uppercase tracking-wider font-bold mb-1">{pick(lang, copy.materials)}</div>
                            <div className="text-sm font-medium text-midnight-indigo">Natural Stone</div>
                        </div>
                        <div>
                            <div className="text-xs text-muted-foreground uppercase tracking-wider font-bold mb-1">{pick(lang, copy.artisan)}</div>
                            <div className="text-sm font-medium text-midnight-indigo">Meera Devi</div>
                        </div>
                    </div>
                </div>

                <button
                    id="sim-btn-download"
                    data-tutorial-target="sim-btn-download"
                    className="w-full py-4 bg-terracotta text-white rounded-xl font-medium shadow-sm active:scale-95 flex items-center justify-center gap-2 text-lg hover:bg-orange-700 transition-colors"
                >
                    <span aria-hidden="true">📄</span> {pick(lang, copy.download)}
                </button>
            </div>

            <div className="flex-1 bg-white border border-stone-200 shadow-sm rounded-2xl p-8 flex flex-col relative">
                <div className="absolute top-4 right-4 flex gap-3">
                    <button className="w-10 h-10 rounded-full bg-[#25D366]/10 text-[#25D366] flex items-center justify-center text-xl hover:bg-[#25D366]/20 transition-colors tooltip-wrapper">
                        <span className="tooltip">{pick(lang, copy.whatsapp)}</span>
                        <span aria-hidden="true">💬</span>
                    </button>
                    <button className="w-10 h-10 rounded-full border border-stone-200 text-stone-600 flex items-center justify-center hover:bg-stone-50 transition-colors">
                        <span aria-hidden="true">📋</span>
                    </button>
                </div>

                <div className="border border-stone-200 rounded-xl p-8 bg-stone-50/50 flex-1 overflow-y-auto">
                    <h3 className="font-serif text-2xl text-midnight-indigo mb-6 pb-4 border-b border-stone-200">
                        Hand-Painted Pichwai Miniature - Shrinathji Desktop Decor
                    </h3>
                    <div className="prose prose-stone prose-p:leading-relaxed prose-p:text-midnight-indigo/80">
                        <p>This genuine Pichwai painting from Nathdwara, Rajasthan, depicts Lord Shrinathji with intricate detailing. I used hand-spun cotton cloth, natural stone pigments, and real gold foil for the decorative elements around Krishna.</p>
                        <p>Perfect as a spiritual centerpiece for prayer rooms or an elegant cultural addition to living spaces. 12x15 inches, sold unframed.</p>
                    </div>
                    <div className="mt-8 flex gap-2">
                        <span className="text-terracotta text-sm">#Pichwai</span>
                        <span className="text-terracotta text-sm">#RajasthanArt</span>
                        <span className="text-terracotta text-sm">#HandPainted</span>
                    </div>
                </div>
            </div>
        </div>
    )
}
