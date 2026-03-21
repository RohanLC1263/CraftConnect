import type { Lang } from '../steps'
import { pick } from '../localize'

const copy = {
    title: {
        en: 'Conversation Assistant',
        hi: 'संवाद सहायक',
        kn: 'ಸಂಭಾಷಣೆ ಸಹಾಯಕ',
    },
    subtitle: {
        en: 'Translate customer messages and draft professional replies.',
        hi: 'ग्राहक संदेशों का अनुवाद करें और पेशेवर जवाब तैयार करें।',
        kn: 'ಗ್ರಾಹಕರ ಸಂದೇಶಗಳನ್ನು ಅನುವಾದಿಸಿ ಮತ್ತು ವೃತ್ತಿಪರ ಉತ್ತರಗಳನ್ನು ರಚಿಸಿ.',
    },
    incoming: {
        en: 'Incoming Message (Customer)',
        hi: 'आने वाला संदेश (ग्राहक)',
        kn: 'ಬರುವ ಸಂದೇಶ (ಗ್ರಾಹಕ)',
    },
    outgoing: {
        en: 'Outgoing Reply (Artisan)',
        hi: 'जाने वाला उत्तर (कारीगर)',
        kn: 'ಹೊರಹೋಗುವ ಉತ್ತರ (ಕರಕುಶಲಕರ)',
    },
    customerMessage: {
        en: "Customer's Message (English)",
        hi: 'ग्राहक का संदेश (अंग्रेजी)',
        kn: 'ಗ್ರಾಹಕರ ಸಂದೇಶ (ಇಂಗ್ಲಿಷ್)',
    },
    placeholder: {
        en: 'Paste the English message here...',
        hi: 'यहाँ अंग्रेजी संदेश चिपकाएँ...',
        kn: 'ಇಂಗ್ಲಿಷ್ ಸಂದೇಶವನ್ನು ಇಲ್ಲಿ ಅಂಟಿಸಿ...',
    },
    translateTo: {
        en: 'Translate to',
        hi: 'में अनुवाद करें',
        kn: 'ಗೆ ಅನುವಾದಿಸಿ',
    },
    translation: {
        en: 'Translation',
        hi: 'अनुवाद',
        kn: 'ಅನುವಾದ',
    },
    listen: {
        en: 'Listen',
        hi: 'सुनें',
        kn: 'ಆಲಿಸಿ',
    },
    tone: {
        en: 'Tone: Warm',
        hi: 'लहजा: आत्मीय',
        kn: 'ಧ್ವನಿ: ಆತ್ಮೀಯ',
    },
    intent: {
        en: 'Intent: Product Care',
        hi: 'उद्देश्य: उत्पाद देखभाल',
        kn: 'ಉದ್ದೇಶ: ಉತ್ಪನ್ನ ಆರೈಕೆ',
    },
    hindi: {
        en: 'Hindi',
        hi: 'हिंदी',
        kn: 'ಹಿಂದಿ',
    },
    kannada: {
        en: 'Kannada',
        hi: 'कन्नड़',
        kn: 'ಕನ್ನಡ',
    },
} as const

export function ConversationScreen({ lang }: { lang: Lang }) {
    const targetLanguage = lang === 'hi' ? pick(lang, copy.hindi) : pick(lang, copy.kannada)

    return (
        <div className="w-full h-full bg-canvas p-10 font-sans">
            <div className="mx-auto max-w-4xl space-y-8">
                <div>
                    <h1 className="text-3xl font-bold tracking-tight">{pick(lang, copy.title)}</h1>
                    <p className="text-muted-foreground mt-2">
                        {pick(lang, copy.subtitle)}
                    </p>
                </div>

                <div className="grid w-full grid-cols-2 rounded-lg bg-stone-100 p-1 text-sm font-medium text-stone-600">
                    <div className="rounded-md bg-white px-4 py-3 text-midnight-indigo shadow-sm">{pick(lang, copy.incoming)}</div>
                    <div className="rounded-md px-4 py-3 text-center">{pick(lang, copy.outgoing)}</div>
                </div>

                <div className="rounded-2xl border border-stone-200 bg-white shadow-sm">
                    <div className="border-b border-stone-100 px-6 py-5">
                        <h2 className="text-xl font-semibold text-midnight-indigo">{pick(lang, copy.customerMessage)}</h2>
                    </div>
                    <div className="space-y-4 p-6">
                        <div
                            id="sim-inp-message"
                            data-tutorial-target="sim-inp-message"
                            className="min-h-[140px] rounded-xl border border-stone-200 bg-white px-4 py-4 text-stone-400"
                        >
                            {pick(lang, copy.placeholder)}
                        </div>
                        <div className="flex gap-4">
                            <div className="rounded-md border border-stone-200 bg-white px-4 py-3 text-sm text-stone-600">{targetLanguage}</div>
                            <button className="rounded-md bg-midnight-indigo px-5 py-3 text-sm font-medium text-white">
                                {pick(lang, copy.translateTo)} {targetLanguage}
                            </button>
                        </div>
                    </div>
                </div>

                <div className="rounded-2xl border border-stone-200 bg-stone-50/60 shadow-sm">
                    <div className="border-b border-stone-100 px-6 py-5 flex items-center justify-between">
                        <h2 className="text-xl font-semibold text-midnight-indigo">{pick(lang, copy.translation)} ({targetLanguage})</h2>
                        <button className="rounded-md border border-stone-200 bg-white px-4 py-2 text-sm text-stone-600">{pick(lang, copy.listen)}</button>
                    </div>
                    <div className="space-y-4 p-6">
                        <p className="text-lg font-medium leading-relaxed text-midnight-indigo">
                            Namaste Meera ji! I just bought your beautiful Pichwai painting and wanted to ask how best to protect it.
                        </p>
                        <div className="flex gap-2 text-sm text-muted-foreground">
                            <span className="rounded border bg-white px-3 py-1">{pick(lang, copy.tone)}</span>
                            <span className="rounded border bg-white px-3 py-1">{pick(lang, copy.intent)}</span>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    )
}
