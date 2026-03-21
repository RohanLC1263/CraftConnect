import type { Lang } from '../steps'
import { pick } from '../localize'

const copy = {
    title: {
        en: 'Customize Your Listing',
        hi: 'अपनी लिस्टिंग को अनुकूलित करें',
        kn: 'ನಿಮ್ಮ ಪಟ್ಟಿಯನ್ನು ಹೊಂದಿಸಿ',
    },
    subtitle: {
        en: 'Answer a few questions about your artwork in your preferred language',
        hi: 'अपनी पसंदीदा भाषा में अपनी कला के बारे में कुछ सवालों के जवाब दें',
        kn: 'ನಿಮ್ಮ ಇಷ್ಟದ ಭಾಷೆಯಲ್ಲಿ ನಿಮ್ಮ ಕೃತಿಯ ಬಗ್ಗೆ ಕೆಲವು ಪ್ರಶ್ನೆಗಳಿಗೆ ಉತ್ತರಿಸಿ',
    },
    questionCount: {
        en: 'Question 1 of 5',
        hi: '5 में से प्रश्न 1',
        kn: '5ರಲ್ಲಿ ಪ್ರಶ್ನೆ 1',
    },
    answered: {
        en: '0 answered',
        hi: '0 उत्तर दिए गए',
        kn: '0 ಉತ್ತರಿಸಲಾಗಿದೆ',
    },
    questionLabel: {
        en: 'Question',
        hi: 'प्रश्न',
        kn: 'ಪ್ರಶ್ನೆ',
    },
    reply: {
        en: 'Your Reply',
        hi: 'आपका उत्तर',
        kn: 'ನಿಮ್ಮ ಉತ್ತರ',
    },
    translation: {
        en: 'English Translation',
        hi: 'अंग्रेजी अनुवाद',
        kn: 'ಇಂಗ್ಲಿಷ್ ಅನುವಾದ',
    },
    voice: {
        en: 'Voice Input',
        hi: 'वॉइस इनपुट',
        kn: 'ಧ್ವನಿ ಇನ್‌ಪುಟ್',
    },
    transcribe: {
        en: 'Transcribe',
        hi: 'लिप्यंतरण',
        kn: 'ಲಿಪ್ಯಂತರಿಸಿ',
    },
    confirm: {
        en: 'Confirm and Continue',
        hi: 'पुष्टि करें और आगे बढ़ें',
        kn: 'ದೃಢೀಕರಿಸಿ ಮತ್ತು ಮುಂದುವರಿಯಿರಿ',
    },
    kannada: {
        en: 'Kannada',
        hi: 'कन्नड़',
        kn: 'ಕನ್ನಡ',
    },
} as const

export function InterviewScreen({ lang, subStep }: { lang: Lang; subStep: 'record' | 'transcribe' | 'confirm' }) {
    const showTranscript = subStep === 'transcribe' || subStep === 'confirm'
    const selectedLanguage = pick(lang, copy.kannada)

    return (
        <div className="w-full h-full bg-gradient-to-br from-orange-50 via-amber-50 to-orange-100 py-8 px-8 font-sans">
            <div className="max-w-5xl mx-auto">
                <div className="bg-white rounded-2xl shadow-lg p-6 mb-6">
                    <div className="flex items-center justify-between mb-4">
                        <div>
                            <h1 className="text-4xl font-bold text-gray-900 mb-2">{pick(lang, copy.title)}</h1>
                            <p className="text-lg text-gray-600">{pick(lang, copy.subtitle)}</p>
                        </div>
                        <div className="px-4 py-2 border-2 border-orange-200 rounded-lg bg-white text-gray-900 font-medium">{selectedLanguage}</div>
                    </div>
                </div>

                <div className="bg-white rounded-2xl shadow-xl p-8 border border-orange-100">
                    <div className="mb-8 flex items-center gap-3 text-sm text-stone-500">
                        <span className="rounded-full bg-orange-100 px-3 py-1 text-orange-700 font-medium">{pick(lang, copy.questionCount)}</span>
                        <span>{pick(lang, copy.answered)}</span>
                    </div>

                    <div className="mb-6 rounded-2xl border border-stone-200 bg-orange-50/40 p-6">
                        <div className="text-sm uppercase tracking-wider text-stone-400 mb-2">{pick(lang, copy.questionLabel)}</div>
                        <h2 className="font-serif text-3xl text-midnight-indigo leading-tight">
                            What materials did you use to create this Pichwai painting?
                        </h2>
                    </div>

                    <div className="w-full max-w-3xl mx-auto space-y-6 mt-8">
                        <div className="space-y-4">
                            <div className="space-y-2">
                                <label className="block text-sm font-medium text-gray-700">{pick(lang, copy.reply)} ({selectedLanguage})</label>
                                <textarea
                                    readOnly
                                    value={showTranscript ? 'I used hand-spun cotton cloth, natural pigments, and gold foil accents.' : ''}
                                    className="w-full p-4 rounded-xl border border-gray-200 bg-gray-50 text-gray-800 text-lg resize-none"
                                    rows={3}
                                />
                            </div>

                            <div className="space-y-2">
                                <label className="block text-sm font-medium text-gray-700">{pick(lang, copy.translation)}</label>
                                <textarea
                                    readOnly
                                    value={showTranscript ? 'I used hand-spun cotton cloth, natural pigments, and gold foil accents.' : ''}
                                    className="w-full p-4 rounded-xl border border-gray-300 bg-white text-gray-900 text-lg shadow-sm resize-none font-medium"
                                    rows={3}
                                />
                            </div>
                        </div>

                        <div className="flex items-center justify-center gap-4 pt-2 min-h-[72px]">
                            {subStep === 'record' && (
                                <button
                                    id="sim-btn-record"
                                    data-tutorial-target="sim-btn-record"
                                    className="flex items-center space-x-2 px-6 py-3 rounded-lg font-semibold bg-white text-gray-700 border border-gray-300 hover:bg-gray-50 shadow-sm"
                                >
                                    <span>{pick(lang, copy.voice)}</span>
                                </button>
                            )}

                            {subStep === 'transcribe' && (
                                <button
                                    id="sim-btn-transcribe"
                                    data-tutorial-target="sim-btn-transcribe"
                                    className="flex items-center space-x-2 px-8 py-3 bg-orange-600 text-white rounded-lg hover:bg-orange-700 shadow-md font-medium"
                                >
                                    <span>{pick(lang, copy.transcribe)}</span>
                                </button>
                            )}

                            {subStep === 'confirm' && (
                                <button
                                    id="sim-btn-confirm"
                                    data-tutorial-target="sim-btn-confirm"
                                    className="flex items-center space-x-2 px-8 py-3 bg-orange-600 text-white rounded-lg hover:bg-orange-700 shadow-md font-medium"
                                >
                                    <span>{pick(lang, copy.confirm)}</span>
                                </button>
                            )}
                        </div>
                    </div>
                </div>
            </div>
        </div>
    )
}
