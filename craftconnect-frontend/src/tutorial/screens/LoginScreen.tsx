import type { Lang } from '../steps'
import { pick } from '../localize'

const copy = {
    brandTagline: {
        en: 'Join the artisan community',
        hi: 'कारीगर समुदाय से जुड़ें',
        kn: 'ಕರಕುಶಲಕರ ಸಮುದಾಯಕ್ಕೆ ಸೇರಿ',
    },
    welcomeBack: {
        en: 'Welcome back to your studio',
        hi: 'अपने स्टूडियो में फिर से स्वागत है',
        kn: 'ನಿಮ್ಮ ಸ್ಟುಡಿಯೊಗೆ ಮತ್ತೆ ಸ್ವಾಗತ',
    },
    login: {
        en: 'Login',
        hi: 'लॉग इन',
        kn: 'ಲಾಗಿನ್',
    },
    signup: {
        en: 'Sign Up',
        hi: 'साइन अप',
        kn: 'ಸೈನ್ ಅಪ್',
    },
    fullName: {
        en: 'Full Name',
        hi: 'पूरा नाम',
        kn: 'ಪೂರ್ಣ ಹೆಸರು',
    },
    phone: {
        en: 'Phone (Optional)',
        hi: 'फोन (वैकल्पिक)',
        kn: 'ಫೋನ್ (ಐಚ್ಛಿಕ)',
    },
    email: {
        en: 'Email',
        hi: 'ईमेल',
        kn: 'ಇಮೇಲ್',
    },
    password: {
        en: 'Password',
        hi: 'पासवर्ड',
        kn: 'ಪಾಸ್‌ವರ್ಡ್',
    },
    createAccount: {
        en: 'Create free account',
        hi: 'मुफ्त खाता बनाएं',
        kn: 'ಉಚಿತ ಖಾತೆ ರಚಿಸಿ',
    },
} as const

export function LoginScreen({ lang, mode = 'signup' }: { lang: Lang; mode?: 'signup' | 'login' }) {
    const isSignup = mode === 'signup'

    return (
        <div className="min-h-full bg-[#0F172A] flex items-center justify-center p-10 font-sans">
            <div className="w-full max-w-md">
                <div className="text-center mb-8">
                    <div className="font-serif text-3xl font-bold text-white tracking-wide">CraftConnect</div>
                    <p className="text-white/40 text-sm mt-2">
                        {isSignup ? pick(lang, copy.brandTagline) : pick(lang, copy.welcomeBack)}
                    </p>
                </div>

                <div className="bg-white/5 border border-white/10 rounded-2xl p-8 shadow-2xl backdrop-blur-sm">
                    <div className="flex gap-4 mb-8 border-b border-white/10 pb-1">
                        <button className={`pb-3 text-sm font-medium ${!isSignup ? 'text-[#E07A5F] border-b-2 border-[#E07A5F]' : 'text-white/40'}`}>{pick(lang, copy.login)}</button>
                        <button className={`pb-3 text-sm font-medium ${isSignup ? 'text-[#E07A5F] border-b-2 border-[#E07A5F]' : 'text-white/40'}`}>{pick(lang, copy.signup)}</button>
                    </div>

                    <div className="space-y-5">
                        {isSignup && (
                            <>
                                <div>
                                    <label className="block text-xs uppercase tracking-wider text-white/50 mb-1.5 font-medium">{pick(lang, copy.fullName)}</label>
                                    <div className="w-full bg-black/20 border border-white/10 rounded-lg py-3 px-4 text-white/75">Meera Devi</div>
                                </div>
                                <div>
                                    <label className="block text-xs uppercase tracking-wider text-white/50 mb-1.5 font-medium">{pick(lang, copy.phone)}</label>
                                    <div className="w-full bg-black/20 border border-white/10 rounded-lg py-3 px-4 text-white/60">+91 98765 43210</div>
                                </div>
                            </>
                        )}

                        <div>
                            <label className="block text-xs uppercase tracking-wider text-white/50 mb-1.5 font-medium">{pick(lang, copy.email)}</label>
                            <div className="w-full bg-black/20 border border-white/10 rounded-lg py-3 px-4 text-white/75">artisan@craftconnect.in</div>
                        </div>
                        <div>
                            <label className="block text-xs uppercase tracking-wider text-white/50 mb-1.5 font-medium">{pick(lang, copy.password)}</label>
                            <div className="w-full bg-black/20 border border-white/10 rounded-lg py-3 px-4 text-white/30">........</div>
                        </div>

                        {isSignup ? (
                            <button
                                id="sim-btn-signup"
                                data-tutorial-target="sim-btn-signup"
                                className="w-full bg-[#E07A5F] text-white font-bold py-3.5 rounded-lg shadow-lg active:scale-[0.98] transition-all"
                            >
                                {pick(lang, copy.createAccount)}
                            </button>
                        ) : (
                            <button
                                id="sim-btn-signin"
                                data-tutorial-target="sim-btn-signin"
                                className="w-full bg-[#E07A5F] text-white font-bold py-3.5 rounded-lg shadow-lg active:scale-[0.98] transition-all"
                            >
                                {pick(lang, copy.login)}
                            </button>
                        )}
                    </div>
                </div>
            </div>
        </div>
    )
}
