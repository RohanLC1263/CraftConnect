import type { Lang } from '../steps'
import { pick } from '../localize'

const copy = {
    title: {
        en: 'Begin Your Craft Journey',
        hi: 'अपनी क्राफ्ट यात्रा शुरू करें',
        kn: 'ನಿಮ್ಮ ಕರಕುಶಲ ಪ್ರಯಾಣ ಆರಂಭಿಸಿ',
    },
    subtitle: {
        en: 'Upload an image of your handcrafted item to discover its story',
        hi: 'अपनी हस्तनिर्मित वस्तु की कहानी जानने के लिए उसकी छवि अपलोड करें',
        kn: 'ನಿಮ್ಮ ಕೈಕೆಲಸದ ವಸ್ತುವಿನ ಕಥೆಯನ್ನು ತಿಳಿಯಲು ಅದರ ಚಿತ್ರವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ',
    },
    deleteAll: {
        en: 'Delete All Missions',
        hi: 'सभी मिशन हटाएं',
        kn: 'ಎಲ್ಲ ಮಿಷನ್‌ಗಳನ್ನು ಅಳಿಸಿ',
    },
    start: {
        en: 'Start New Analysis',
        hi: 'नया विश्लेषण शुरू करें',
        kn: 'ಹೊಸ ವಿಶ್ಲೇಷಣೆ ಆರಂಭಿಸಿ',
    },
    completed: {
        en: 'Completed',
        hi: 'पूर्ण',
        kn: 'ಪೂರ್ಣಗೊಂಡಿದೆ',
    },
    inProgress: {
        en: 'In Progress',
        hi: 'प्रगति में',
        kn: 'ಪ್ರಗತಿಯಲ್ಲಿದೆ',
    },
    nextMission: {
        en: 'Your next mission begins here',
        hi: 'आपका अगला मिशन यहीं से शुरू होता है',
        kn: 'ನಿಮ್ಮ ಮುಂದಿನ ಮಿಷನ್ ಇಲ್ಲಿ ಆರಂಭವಾಗುತ್ತದೆ',
    },
} as const

export function StudioScreen({ lang }: { lang: Lang }) {
    return (
        <div className="w-full h-full bg-canvas px-12 py-10 font-sans overflow-y-auto">
            <div className="flex justify-between items-center w-full mb-12">
                <div>
                    <h1 className="text-4xl font-serif text-midnight-indigo tracking-tight font-medium mb-2">
                        {pick(lang, copy.title)}
                    </h1>
                    <p className="text-muted-foreground">
                        {pick(lang, copy.subtitle)}
                    </p>
                </div>
                <div className="flex items-center gap-3">
                    <button className="rounded-full px-6 py-3 border border-stone-200 bg-white text-stone-600 shadow-sm">
                        {pick(lang, copy.deleteAll)}
                    </button>
                    <button
                        id="sim-btn-start-analysis"
                        data-tutorial-target="sim-btn-start-analysis"
                        className="rounded-full px-8 py-3 bg-terracotta text-white shadow-lg transition-all active:scale-95"
                    >
                        {pick(lang, copy.start)}
                    </button>
                </div>
            </div>

            <div className="grid grid-cols-3 gap-6 w-full">
                <div className="group bg-white rounded-xl border border-stone-200 overflow-hidden shadow-sm">
                    <div className="h-48 bg-gradient-to-br from-orange-100 to-amber-50"></div>
                    <div className="p-5">
                        <div className="flex items-center justify-between mb-2">
                            <h3 className="font-serif text-xl font-medium text-midnight-indigo">Analysis of pichwai.jpg</h3>
                            <span className="px-3 py-1 text-xs font-bold rounded-full bg-green-100 text-green-800">{pick(lang, copy.completed)}</span>
                        </div>
                        <p className="text-sm text-muted-foreground">2 days ago</p>
                    </div>
                </div>
                <div className="group bg-white rounded-xl border border-stone-200 overflow-hidden shadow-sm opacity-80">
                    <div className="h-48 bg-gradient-to-br from-sky-100 to-cyan-50"></div>
                    <div className="p-5">
                        <div className="flex items-center justify-between mb-2">
                            <h3 className="font-serif text-xl font-medium text-midnight-indigo">Blue pottery vase</h3>
                            <span className="px-3 py-1 text-xs font-bold rounded-full bg-amber-100 text-amber-800">{pick(lang, copy.inProgress)}</span>
                        </div>
                        <p className="text-sm text-muted-foreground">5 hours ago</p>
                    </div>
                </div>
                <div className="group bg-white rounded-xl border border-dashed border-stone-300 flex items-center justify-center min-h-[280px] bg-stone-50 text-stone-400">
                    {pick(lang, copy.nextMission)}
                </div>
            </div>
        </div>
    )
}
