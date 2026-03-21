import { useState, useEffect, useRef } from 'react';
import { Volume2, Copy, Check } from 'lucide-react';
import { useTranslation, Trans } from 'react-i18next';

export default function ReportGuidance() {
    const [isPlaying, setIsPlaying] = useState(false);
    const [isCopied, setIsCopied] = useState(false);
    const { t } = useTranslation();

    const audioScript = t("report.guidance.step1", { lng: 'en' }) + " " +
        t("report.guidance.step2", { lng: 'en' }) + " " +
        t("report.guidance.step3", { lng: 'en' }) + " " +
        t("report.guidance.step4", { lng: 'en' }) + " " +
        t("report.guidance.cta_ready_1", { lng: 'en' }) +
        t("report.guidance.cta_ready_2", { lng: 'en' }) + " " +
        t("report.guidance.cta_desc", { lng: 'en' });

    const utteranceRef = useRef<SpeechSynthesisUtterance | null>(null);

    useEffect(() => {
        return () => {
            window.speechSynthesis.cancel();
        };
    }, []);

    const toggleListen = () => {
        if (isPlaying) {
            window.speechSynthesis.cancel();
            setIsPlaying(false);
            return;
        }

        const utterance = new SpeechSynthesisUtterance(audioScript);
        utterance.lang = 'en-IN';
        utterance.rate = 0.88;

        utterance.onend = () => setIsPlaying(false);
        utterance.onerror = () => setIsPlaying(false);

        utteranceRef.current = utterance;
        window.speechSynthesis.speak(utterance);
        setIsPlaying(true);
    };

    const handleCopy = async () => {
        const textToCopy = `Title: [Your craft name] — Handcrafted by [Your name], [Your village/city]

Description: [Paste the full description from your report here]

Key features:
- [Feature 1 from your report]
- [Feature 2 from your report]
- [Feature 3 from your report]

Tags: [Copy the tags from your report, separated by commas]`;
        try {
            await navigator.clipboard.writeText(textToCopy);
            setIsCopied(true);
            setTimeout(() => setIsCopied(false), 2000);
        } catch (err) {
            console.error('Failed to copy', err);
        }
    };

    return (
        <div className="mt-12 mb-24 max-w-5xl mx-auto space-y-8 font-sans">
            <style>{`
                @keyframes fadeUp {
                    from { opacity: 0; transform: translateY(12px); }
                    to { opacity: 1; transform: translateY(0); }
                }
                .animate-fade-up {
                    animation: fadeUp 0.45s ease backwards;
                }
                .delay-1 { animation-delay: 0.05s; }
                .delay-2 { animation-delay: 0.1s; }
                .delay-3 { animation-delay: 0.15s; }
                .delay-4 { animation-delay: 0.2s; }
                .delay-5 { animation-delay: 0.25s; }
                .delay-6 { animation-delay: 0.3s; }
                
                @keyframes shimmer {
                    0% { background-position: 200% center; }
                    100% { background-position: -200% center; }
                }
                .animate-shimmer {
                    animation: shimmer 12s linear infinite;
                }
                
                @keyframes waveform {
                    0%, 100% { transform: scaleY(0.4); }
                    50% { transform: scaleY(1); }
                }
                .wave-bar {
                    width: 3px;
                    background-color: white;
                    border-radius: 999px;
                    transform-origin: bottom;
                    animation: waveform 1s ease-in-out infinite;
                }
            `}</style>

            {/* 1. Section intro */}
            <div className="text-center space-y-3 animate-fade-up delay-1">
                <div className="flex items-center justify-center gap-3">
                    <div className="h-[1px] w-8 bg-[#9A3412]/20"></div>
                    <span className="text-[#9A3412] text-xs font-medium tracking-widest uppercase">{t("report.guidance.after_report")}</span>
                    <div className="h-[1px] w-8 bg-[#9A3412]/20"></div>
                </div>
                <h2 className="font-serif text-3xl text-[#0F172A]">
                    {t("report.guidance.what_to_do_next_1")}<span className="italic text-[#9A3412]">{t("report.guidance.what_to_do_next_2")}</span>
                </h2>
                <p className="text-stone-500 font-light w-full max-w-lg mx-auto">
                    {t("report.guidance.subtitle")}
                </p>
            </div>

            {/* 2. Listen bar */}
            <div className="bg-[#0F172A] rounded-2xl p-4 flex flex-col sm:flex-row items-center justify-between gap-4 animate-fade-up delay-2 shadow-sm">
                <div className="flex items-center gap-4 pl-2">
                    <div className="w-10 h-10 rounded-full bg-[#9A3412]/20 flex items-center justify-center text-[#E2B7A8]">
                        <Volume2 className="w-5 h-5 pointer-events-none" />
                    </div>
                    <div>
                        <div className="text-white font-medium text-sm">{t("report.guidance.prefer_listen")}</div>
                        <div className="text-stone-400 text-xs mt-0.5">{t("report.guidance.listen_desc")}</div>
                    </div>
                </div>
                <button
                    onClick={toggleListen}
                    className="flex items-center justify-center min-w-[160px] gap-2 px-5 py-2.5 bg-[#9A3412] hover:bg-[#B45309] text-white rounded-lg font-medium text-sm transition-all shadow-md active:scale-95"
                >
                    {isPlaying ? (
                        <>
                            <div className="flex items-end h-4 gap-[2px] mr-1">
                                <div className="wave-bar h-4" style={{ animationDelay: '0.0s' }}></div>
                                <div className="wave-bar h-4" style={{ animationDelay: '0.2s' }}></div>
                                <div className="wave-bar h-4" style={{ animationDelay: '0.4s' }}></div>
                                <div className="wave-bar h-4" style={{ animationDelay: '0.1s' }}></div>
                                <div className="wave-bar h-4" style={{ animationDelay: '0.3s' }}></div>
                            </div>
                            {t("report.guidance.stop_btn")}
                        </>
                    ) : (
                        <>
                            {t("report.guidance.listen_btn")}
                        </>
                    )}
                </button>
            </div>

            {/* 3. Steps — 2×2 grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {/* Step 1 */}
                <div className="relative overflow-hidden bg-[#FDF7F3] border border-[#9A3412]/20 rounded-2xl p-6 transition-all hover:-translate-y-[2px] hover:shadow-md animate-fade-up delay-3 group">
                    <div className="absolute -top-4 -right-2 font-serif text-[80px] text-[#9A3412]/5 pointer-events-none select-none">1</div>
                    <div className="w-6 h-6 rounded-lg bg-[#9A3412]/10 text-[#9A3412] flex items-center justify-center text-xs font-semibold mb-3">1</div>
                    <p className="text-sm text-stone-700 leading-relaxed relative z-10">
                        <Trans i18nKey="report.guidance.step1">
                            Open your downloaded report. Find the section called <strong className="font-semibold text-[#0F172A]">Listing Description</strong>. This is your product description — written in professional English, ready to paste.
                        </Trans>
                    </p>
                </div>
                {/* Step 2 */}
                <div className="relative overflow-hidden bg-white border border-stone-200 rounded-2xl p-6 transition-all hover:-translate-y-[2px] hover:shadow-md animate-fade-up delay-3 group">
                    <div className="absolute -top-4 -right-2 font-serif text-[80px] text-[#9A3412]/5 pointer-events-none select-none">2</div>
                    <div className="w-6 h-6 rounded-lg bg-[#9A3412]/10 text-[#9A3412] flex items-center justify-center text-xs font-semibold mb-3">2</div>
                    <p className="text-sm text-stone-700 leading-relaxed relative z-10">
                        <Trans i18nKey="report.guidance.step2">
                            Copy the <strong className="font-semibold text-[#0F172A]">Title</strong>, <strong className="font-semibold text-[#0F172A]">Short Description</strong>, and <strong className="font-semibold text-[#0F172A]">Key Features</strong> from the report. These map directly to listing fields on every major marketplace.
                        </Trans>
                    </p>
                </div>
                {/* Step 3 */}
                <div className="relative overflow-hidden bg-white border border-stone-200 rounded-2xl p-6 transition-all hover:-translate-y-[2px] hover:shadow-md animate-fade-up delay-4 group">
                    <div className="absolute -top-4 -right-2 font-serif text-[80px] text-[#9A3412]/5 pointer-events-none select-none">3</div>
                    <div className="w-6 h-6 rounded-lg bg-[#9A3412]/10 text-[#9A3412] flex items-center justify-center text-xs font-semibold mb-3">3</div>
                    <p className="text-sm text-stone-700 leading-relaxed relative z-10">
                        <Trans i18nKey="report.guidance.step3">
                            Use the <strong className="font-semibold text-[#0F172A]">Tags</strong> from your report as search keywords when filling in marketplace listing forms. Buyers search using these exact words.
                        </Trans>
                    </p>
                </div>
                {/* Step 4 */}
                <div className="relative overflow-hidden bg-[#FDF7F3] border border-[#9A3412]/20 rounded-2xl p-6 transition-all hover:-translate-y-[2px] hover:shadow-md animate-fade-up delay-4 group">
                    <div className="absolute -top-4 -right-2 font-serif text-[80px] text-[#9A3412]/5 pointer-events-none select-none">4</div>
                    <div className="w-6 h-6 rounded-lg bg-[#9A3412]/10 text-[#9A3412] flex items-center justify-center text-xs font-semibold mb-3">4</div>
                    <p className="text-sm text-stone-700 leading-relaxed relative z-10">
                        {t("report.guidance.step4")}
                    </p>
                </div>
            </div>

            {/* 4. Template block */}
            <div className="bg-[#0F172A] rounded-2xl overflow-hidden animate-fade-up delay-5 shadow-sm">
                <div className="px-5 py-3 border-b border-white/10 flex items-center justify-between">
                    <div className="flex items-center gap-2">
                        <div className="w-2 h-2 rounded-full bg-[#9A3412]"></div>
                        <span className="text-white text-sm font-medium">{t("report.guidance.template_title")}</span>
                    </div>
                    <button
                        onClick={handleCopy}
                        className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-md text-xs font-medium transition-colors ${isCopied ? 'bg-green-500/20 text-green-400' : 'bg-white/5 hover:bg-white/10 text-stone-300'
                            }`}
                    >
                        {isCopied ? (
                            <>
                                <Check className="w-3.5 h-3.5" />
                                {t("report.guidance.copied")}
                            </>
                        ) : (
                            <>
                                <Copy className="w-3.5 h-3.5" />
                                {t("report.guidance.copy")}
                            </>
                        )}
                    </button>
                </div>
                <div className="p-5 overflow-x-auto text-[13px] leading-relaxed whitespace-pre-wrap font-mono relative tab-size-4">
                    <span className="text-[rgba(254,240,231,0.6)]">Title:</span> <span className="text-white/80">[Your craft name] — Handcrafted by [Your name], [Your village/city]</span>{'\n\n'}
                    <span className="text-[rgba(254,240,231,0.6)]">Description:</span> <span className="text-white/80">[Paste the full description from your report here]</span>{'\n\n'}
                    <span className="text-[rgba(254,240,231,0.6)]">Key features:</span>{'\n'}
                    <span className="text-white/80">- [Feature 1 from your report]</span>{'\n'}
                    <span className="text-white/80">- [Feature 2 from your report]</span>{'\n'}
                    <span className="text-white/80">- [Feature 3 from your report]</span>{'\n\n'}
                    <span className="text-[rgba(254,240,231,0.6)]">Tags:</span> <span className="text-white/80">[Copy the tags from your report, separated by commas]</span>
                </div>
            </div>

            {/* 5. CTA strip */}
            <div className="relative rounded-2xl overflow-hidden animate-fade-up delay-6 shadow-lg">
                <div
                    className="absolute inset-0 z-0 animate-shimmer"
                    style={{
                        background: 'linear-gradient(135deg, #9A3412, #B45309, #7C2D12)',
                        backgroundSize: '200% 100%'
                    }}
                ></div>
                {/* Subtle geometric overlay */}
                <div
                    className="absolute inset-0 z-0 opacity-[0.025]"
                    style={{
                        backgroundImage: 'radial-gradient(#fff 1px, transparent 1px)',
                        backgroundSize: '16px 16px'
                    }}
                ></div>

                <div className="relative z-10 p-6 sm:p-8 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-6">
                    <div className="max-w-md">
                        <h3 className="font-serif text-2xl text-white mb-2">
                            {t("report.guidance.cta_ready_1")}<span className="italic text-[#FDF7F3]">{t("report.guidance.cta_ready_2")}</span>
                        </h3>
                        <p className="text-white/80 text-sm font-light leading-relaxed">
                            {t("report.guidance.cta_desc")}
                        </p>
                    </div>
                    <div className="flex-shrink-0 flex flex-col gap-2.5">
                        <div className="flex items-center gap-3">
                            <div className="w-1.5 h-1.5 rounded-full bg-white/40"></div>
                            <span className="text-white/90 text-sm font-medium">{t("report.guidance.cta_point1")}</span>
                        </div>
                        <div className="flex items-center gap-3">
                            <div className="w-1.5 h-1.5 rounded-full bg-white/40"></div>
                            <span className="text-white/90 text-sm font-medium">{t("report.guidance.cta_point2")}</span>
                        </div>
                        <div className="flex items-center gap-3">
                            <div className="w-1.5 h-1.5 rounded-full bg-white/40"></div>
                            <span className="text-white/90 text-sm font-medium">{t("report.guidance.cta_point3")}</span>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}
