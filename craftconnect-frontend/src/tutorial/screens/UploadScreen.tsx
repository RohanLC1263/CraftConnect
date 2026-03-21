import type { Lang } from '../steps'
import { pick } from '../localize'

const copy = {
    title: {
        en: "The Artisan's Studio",
        hi: 'कारीगर का स्टूडियो',
        kn: 'ಕರಕುಶಲಕರ ಸ್ಟುಡಿಯೊ',
    },
    subtitle: {
        en: 'A digital workspace for documenting, analyzing, and preserving your handcrafted heritage.',
        hi: 'आपकी हस्तनिर्मित विरासत को दर्ज करने, विश्लेषित करने और सुरक्षित रखने के लिए एक डिजिटल कार्यस्थल।',
        kn: 'ನಿಮ್ಮ ಕೈಕೆಲಸದ ಪರಂಪರೆಯನ್ನು ದಾಖಲಿಸಲು, ವಿಶ್ಲೇಷಿಸಲು ಮತ್ತು ಉಳಿಸಲು ಇರುವ ಡಿಜಿಟಲ್ ಕಾರ್ಯಸ್ಥಳ.',
    },
    masterpiece: {
        en: 'Your Masterpiece',
        hi: 'आपकी उत्कृष्ट रचना',
        kn: 'ನಿಮ್ಮ ಅದ್ಭುತ ಕೃತಿ',
    },
    place: {
        en: 'Place your craft here',
        hi: 'अपनी कला यहां रखें',
        kn: 'ನಿಮ್ಮ ಕೃತಿಯನ್ನು ಇಲ್ಲಿ ಇರಿಸಿ',
    },
    help: {
        en: 'Upload a clear, well-lit photo to begin the analysis ritual',
        hi: 'विश्लेषण शुरू करने के लिए साफ और अच्छी रोशनी वाली तस्वीर अपलोड करें',
        kn: 'ವಿಶ್ಲೇಷಣೆಯನ್ನು ಆರಂಭಿಸಲು ಸ್ಪಷ್ಟ ಹಾಗೂ ಚೆನ್ನಾಗಿ ಬೆಳಕಿರುವ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ',
    },
} as const

export function UploadScreen({ lang }: { lang: Lang }) {
    return (
        <div className="w-full h-full bg-canvas px-12 py-10 flex flex-col font-sans">
            <div className="text-center mb-10">
                <h1 className="font-serif text-5xl text-midnight-indigo tracking-tight mb-3">{pick(lang, copy.title)}</h1>
                <p className="text-lg text-stone-500 font-light max-w-2xl mx-auto">
                    {pick(lang, copy.subtitle)}
                </p>
            </div>

            <div className="flex-1 flex items-center justify-center">
                <div
                    id="sim-btn-upload-zone"
                    data-tutorial-target="sim-btn-upload-zone"
                    className="w-full max-w-3xl min-h-[520px] border-2 border-dashed border-stone-300 rounded-[32px] bg-white shadow-sm flex flex-col items-center justify-center cursor-pointer relative overflow-hidden transition-all hover:border-terracotta/50 hover:bg-orange-50/30"
                >
                    <div className="absolute inset-0 bg-gradient-to-br from-orange-50/40 to-transparent opacity-80"></div>
                    <div className="relative z-10 text-center">
                        <div className="mx-auto mb-6 h-32 w-32 rounded-full bg-amber-50 border border-amber-100"></div>
                        <h2 className="text-2xl font-serif text-midnight-indigo mb-2">{pick(lang, copy.masterpiece)}</h2>
                        <p className="text-stone-500 mb-2">{pick(lang, copy.place)}</p>
                        <p className="text-sm text-stone-400 mb-8">JPG, PNG, WEBP UP TO 10MB</p>
                        <div className="inline-flex items-center gap-2 rounded-full bg-stone-100 px-4 py-2 text-sm text-stone-500">
                            {pick(lang, copy.help)}
                        </div>
                    </div>
                </div>
            </div>
        </div>
    )
}
