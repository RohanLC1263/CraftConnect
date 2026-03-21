import { Volume2, VolumeX, Hand, ChevronsDown } from 'lucide-react';
import { useEffect, useMemo, useState, useRef, useLayoutEffect } from 'react';
import type { Lang, TutorialStep } from './steps';

interface EngineProps {
    step: TutorialStep;
    stepIndex: number;
    totalSteps: number;
    scale: number;
    simInnerRef: React.RefObject<HTMLDivElement>;
    lang: Lang;
    onStepComplete: () => void;
}

interface Spot { x: number; y: number; w: number; h: number; }

const STATIC_TUTORIAL_AUDIO: Partial<Record<Lang, Record<string, string>>> = {
    hi: {
        'login-signup': '/tutorial-audio/hi/h1.mp3',
        'login-signin': '/tutorial-audio/hi/h2.mp3',
        'studio-start-analysis': '/tutorial-audio/hi/h3.mp3',
        'upload-photo': '/tutorial-audio/hi/h4.mp3',
        'analysis-start-interview': '/tutorial-audio/hi/h5.mp3',
        'interview-record': '/tutorial-audio/hi/h6.mp3',
        'interview-transcribe': '/tutorial-audio/hi/h7.mp3',
        'interview-confirm': '/tutorial-audio/hi/h8.mp3',
        'draft-review': '/tutorial-audio/hi/h9.mp3',
        'review-seal': '/tutorial-audio/hi/h10.mp3',
        'collection-open': '/tutorial-audio/hi/h11.mp3',
        'report-download': '/tutorial-audio/hi/h12.mp3',
        'conversation-input': '/tutorial-audio/hi/h13.mp3',
    },
    kn: {
        'login-signup': '/tutorial-audio/kn/k1.mp3',
        'login-signin': '/tutorial-audio/kn/k2.mp3',
        'studio-start-analysis': '/tutorial-audio/kn/k3.mp3',
        'upload-photo': '/tutorial-audio/kn/k4.mp3',
        'analysis-start-interview': '/tutorial-audio/kn/k5.mp3',
        'interview-record': '/tutorial-audio/kn/k6.mp3',
        'interview-transcribe': '/tutorial-audio/kn/k7.mp3',
        'interview-confirm': '/tutorial-audio/kn/k8.mp3',
        'draft-review': '/tutorial-audio/kn/k9.mp3',
        'review-seal': '/tutorial-audio/kn/k10.mp3',
        'collection-open': '/tutorial-audio/kn/k11.mp3',
        'report-download': '/tutorial-audio/kn/k12.mp3',
        'conversation-input': '/tutorial-audio/kn/k13.mp3',
    },
};

export function TutorialEngine({ step, stepIndex, totalSteps, scale, simInnerRef, lang, onStepComplete }: EngineProps) {
    const [spot, setSpot] = useState<Spot | null>(null);
    const [isPlaying, setIsPlaying] = useState(false);
    const [voicesReady, setVoicesReady] = useState(false);
    const [cardStyle, setCardStyle] = useState({ mounted: false, left: 0, top: 0, side: 'right', btnCY: 0, btnCX: 0 });
    const speechRef = useRef<SpeechSynthesisUtterance | null>(null);
    const fileAudioRef = useRef<HTMLAudioElement | null>(null);

    const staticAudioUrl = STATIC_TUTORIAL_AUDIO[lang]?.[step.id] ?? null;

    const stopAudio = () => {
        window.speechSynthesis.cancel();
        speechRef.current = null;
        if (fileAudioRef.current) {
            fileAudioRef.current.pause();
            fileAudioRef.current.currentTime = 0;
            fileAudioRef.current = null;
        }
        setIsPlaying(false);
    };

    const targetVoice = useMemo(() => {
        const voices = window.speechSynthesis.getVoices();
        const localePrefix = { en: 'en', hi: 'hi', kn: 'kn' }[lang] ?? 'en';
        const exactLocale = { en: 'en-IN', hi: 'hi-IN', kn: 'kn-IN' }[lang] ?? 'en-IN';

        const exact = voices.find((voice) => voice.lang.toLowerCase() === exactLocale.toLowerCase());
        if (exact) return exact;

        const sameLanguage = voices.find((voice) => voice.lang.toLowerCase().startsWith(`${localePrefix.toLowerCase()}-`));
        return sameLanguage ?? null;
    }, [lang, voicesReady]);

    const audioSupported = Boolean(staticAudioUrl || targetVoice);

    const measureSpot = () => {
        if (!simInnerRef.current) return;
        const inner = simInnerRef.current;
        const tgt = inner.querySelector(`#${step.targetId}`);
        if (!tgt) return;

        const iRect = inner.getBoundingClientRect();
        const tRect = tgt.getBoundingClientRect();
        const pad = 10;

        const x = (tRect.left - iRect.left) / scale - pad;
        const y = (tRect.top - iRect.top) / scale - pad;
        const w = tRect.width / scale + pad * 2;
        const h = tRect.height / scale + pad * 2;

        setSpot((prev) => {
            if (
                prev &&
                Math.abs(prev.x - x) < 1 &&
                Math.abs(prev.y - y) < 1 &&
                Math.abs(prev.w - w) < 1 &&
                Math.abs(prev.h - h) < 1
            ) {
                return prev;
            }
            return { x, y, w, h };
        });
    };

    useLayoutEffect(() => {
        measureSpot();

        const inner = simInnerRef.current;
        if (!inner) return;

        const resizeObserver = new ResizeObserver(() => {
            measureSpot();
        });
        resizeObserver.observe(inner);

        const timeouts = [0, 180, 360].map((delay) => window.setTimeout(measureSpot, delay));
        window.addEventListener('resize', measureSpot);

        return () => {
            resizeObserver.disconnect();
            timeouts.forEach((id) => window.clearTimeout(id));
            window.removeEventListener('resize', measureSpot);
        };
    }, [step.id, scale, simInnerRef]);

    useEffect(() => {
        if (!spot) return;
        const cardWidth = 348;
        const cardHeight = 272;
        const gap = 16;
        const innerWidth = 1440;
        const innerHeight = 900;

        const { x, y, w, h } = spot;
        const spaceRight = innerWidth - (x + w);
        const spaceLeft = x;
        const spaceBelow = innerHeight - (y + h);

        const side =
            spaceRight >= cardWidth + gap ? 'right' :
                spaceLeft >= cardWidth + gap ? 'left' :
                    spaceBelow >= cardHeight + gap ? 'below' :
                        'above';

        const btnCX = x + w / 2;
        const btnCY = y + h / 2;

        let cardLeft = 0;
        let cardTop = 0;
        if (side === 'right') {
            cardLeft = x + w + gap;
            cardTop = btnCY - cardHeight / 2;
        }
        if (side === 'left') {
            cardLeft = x - cardWidth - gap;
            cardTop = btnCY - cardHeight / 2;
        }
        if (side === 'below') {
            cardLeft = btnCX - cardWidth / 2;
            cardTop = y + h + gap;
        }
        if (side === 'above') {
            cardLeft = btnCX - cardWidth / 2;
            cardTop = y - cardHeight - gap;
        }

        cardLeft = Math.max(12, Math.min(cardLeft, innerWidth - cardWidth - 12));
        cardTop = Math.max(60, Math.min(cardTop, innerHeight - cardHeight - 12));

        setCardStyle((prev) => {
            const samePosition = Math.abs(prev.left - cardLeft) < 1 && Math.abs(prev.top - cardTop) < 1 && prev.side === side;
            if (samePosition && prev.mounted) {
                return { ...prev, left: cardLeft, top: cardTop, side, btnCY, btnCX };
            }
            return { mounted: false, left: cardLeft, top: cardTop, side, btnCY, btnCX };
        });

        const raf1 = requestAnimationFrame(() => {
            const raf2 = requestAnimationFrame(() => {
                setCardStyle((prev) => ({ ...prev, mounted: true }));
            });
            return raf2;
        });

        return () => cancelAnimationFrame(raf1);
    }, [spot?.x, spot?.y, spot?.w, spot?.h]);

    useEffect(() => {
        const updateVoices = () => setVoicesReady((prev) => !prev);
        updateVoices();
        window.speechSynthesis.onvoiceschanged = updateVoices;

        return () => {
            window.speechSynthesis.onvoiceschanged = null;
        };
    }, []);

    const playSpeechAudio = () => {
        if (!targetVoice) return;
        const text = step.audio[lang];
        if (!text) return;

        const utterance = new SpeechSynthesisUtterance(text);
        utterance.lang = targetVoice.lang;
        utterance.voice = targetVoice;
        utterance.rate = 0.9;
        utterance.pitch = 1.02;
        utterance.onend = () => setIsPlaying(false);
        utterance.onerror = () => setIsPlaying(false);
        speechRef.current = utterance;
        window.speechSynthesis.speak(utterance);
        setIsPlaying(true);
    };

    const playStaticAudio = () => {
        if (!staticAudioUrl) return;
        const audio = new Audio(staticAudioUrl);
        fileAudioRef.current = audio;
        audio.onended = () => {
            fileAudioRef.current = null;
            setIsPlaying(false);
        };
        audio.onerror = () => {
            fileAudioRef.current = null;
            setIsPlaying(false);
        };
        audio.play().then(() => {
            setIsPlaying(true);
        }).catch(() => {
            fileAudioRef.current = null;
            setIsPlaying(false);
        });
    };

    const replayAudio = () => {
        if (!audioSupported) {
            return;
        }

        stopAudio();

        if (staticAudioUrl) {
            playStaticAudio();
            return;
        }

        playSpeechAudio();
    };

    useEffect(() => {
        stopAudio();

        if (!audioSupported) {
            return () => stopAudio();
        }

        const timer = window.setTimeout(() => {
            replayAudio();
        }, 350);

        return () => {
            window.clearTimeout(timer);
            stopAudio();
        };
    }, [step.id, lang, audioSupported, staticAudioUrl, targetVoice]);

    const handleClick = (e: React.MouseEvent) => {
        const candidates = document.elementsFromPoint(e.clientX, e.clientY) as HTMLElement[];
        const hit = candidates.find((node) => node.closest('[data-tutorial-target]'));
        const el = hit?.closest('[data-tutorial-target]') as HTMLElement | null;
        if (!el || el.id !== step.targetId) return;

        const rect = el.getBoundingClientRect();
        const size = Math.max(rect.width, rect.height) * 2.5;
        const ripple = document.createElement('div');
        ripple.style.position = 'absolute';
        ripple.style.borderRadius = '50%';
        ripple.style.background = 'rgba(212,168,67,0.4)';
        ripple.style.width = `${size}px`;
        ripple.style.height = `${size}px`;
        ripple.style.left = `${(e.clientX - rect.left) - size / 2}px`;
        ripple.style.top = `${(e.clientY - rect.top) - size / 2}px`;
        ripple.style.animation = 'tutorialRipple 650ms ease forwards';
        ripple.style.pointerEvents = 'none';
        ripple.style.zIndex = '9999';
        el.appendChild(ripple);

        setTimeout(() => {
            if (el.contains(ripple)) {
                el.removeChild(ripple);
            }
            onStepComplete();
        }, 360);
    };

    if (!spot) return null;

    const { x, y, w, h } = spot;
    const { left, top, side, mounted, btnCY, btnCX } = cardStyle;
    const cardWidth = 348;
    const cardHeight = 272;
    const btnInTopHalf = (y + h / 2) < 450;
    const isCircle = spot.w !== 0 && Math.abs(spot.w - spot.h) < 10 && spot.w < 100;
    const triV = Math.max(20, Math.min(btnCY - top, cardHeight - 20));
    const triH = Math.max(20, Math.min(btnCX - left, cardWidth - 20));

    let originTransform = '';
    if (side === 'right') originTransform = 'translateX(16px)';
    if (side === 'left') originTransform = 'translateX(-16px)';
    if (side === 'below') originTransform = 'translateY(14px)';
    if (side === 'above') originTransform = 'translateY(-14px)';

    return (
        <div className="absolute inset-0 z-50 overflow-hidden" onClick={handleClick} style={{ isolation: 'isolate', pointerEvents: 'auto' }}>
            <div className="absolute bg-[#0F172A]/75 pointer-events-none transition-all duration-300 ease-out" style={{ top: 0, left: 0, right: 0, height: `${y * scale}px` }} />
            <div className="absolute bg-[#0F172A]/75 pointer-events-none transition-all duration-300 ease-out" style={{ top: `${(y + h) * scale}px`, left: 0, right: 0, bottom: 0 }} />
            <div className="absolute bg-[#0F172A]/75 pointer-events-none transition-all duration-300 ease-out" style={{ top: `${y * scale}px`, left: 0, width: `${x * scale}px`, height: `${h * scale}px` }} />
            <div className="absolute bg-[#0F172A]/75 pointer-events-none transition-all duration-300 ease-out" style={{ top: `${y * scale}px`, left: `${(x + w) * scale}px`, right: 0, height: `${h * scale}px` }} />

            <div className="absolute pointer-events-none transition-all duration-300 ease-out" style={{ top: `${y * scale}px`, left: `${x * scale}px`, width: `${w * scale}px`, height: `${h * scale}px` }}>
                <div className="absolute inset-0 box-border pointer-events-none" style={{ border: '2.5px solid #9A3412', borderRadius: isCircle ? '50%' : '10px', animation: 'tutorialRing 1.4s ease-in-out infinite' }} />
                {btnInTopHalf ? (
                    <div className="absolute left-1/2 -top-12 -translate-x-1/2 rounded-full bg-white/90 p-2 text-terracotta shadow-sm" style={{ animation: 'arrowBounceDown 0.6s alternate infinite' }}>
                        <ChevronsDown className="h-5 w-5" />
                    </div>
                ) : (
                    <div className="absolute left-1/2 -bottom-12 -translate-x-1/2 rotate-180 rounded-full bg-white/90 p-2 text-terracotta shadow-sm" style={{ animation: 'arrowBounceUp 0.6s alternate infinite' }}>
                        <ChevronsDown className="h-5 w-5" />
                    </div>
                )}
            </div>

            <div className="absolute top-0 left-0 w-[1440px] h-[900px] pointer-events-none" style={{ transformOrigin: 'top left', transform: `scale(${scale})` }}>
                <div
                    key={step.id}
                    className="absolute bg-[#1E293B] pointer-events-auto"
                    style={{
                        width: `${cardWidth}px`,
                        left: `${left}px`,
                        top: `${top}px`,
                        borderRadius: '16px',
                        border: '1px solid rgba(212,168,67,0.22)',
                        boxShadow: '0 24px 64px rgba(0,0,0,0.5), 0 4px 16px rgba(0,0,0,0.3)',
                        opacity: mounted ? 1 : 0,
                        transform: mounted ? 'none' : originTransform,
                        transition: 'opacity 220ms ease, transform 220ms ease',
                    }}
                >
                    <div className="h-[3px] w-full rounded-t-2xl" style={{ background: 'linear-gradient(90deg, #D4A843, #F5C842, #D97706)' }}></div>
                    <div className="absolute w-0 h-0 border-[10px] border-transparent pointer-events-none" style={{ top: side === 'right' || side === 'left' ? `${triV}px` : (side === 'above' ? '100%' : '-20px'), left: side === 'above' || side === 'below' ? `${triH}px` : (side === 'left' ? '100%' : '-20px'), transform: side === 'right' || side === 'left' ? 'translateY(-50%)' : 'translateX(-50%)', borderRightColor: side === 'right' ? '#1E293B' : 'transparent', borderLeftColor: side === 'left' ? '#1E293B' : 'transparent', borderTopColor: side === 'above' ? '#1E293B' : 'transparent', borderBottomColor: side === 'below' ? '#1E293B' : 'transparent' }} />
                    <div className="absolute pointer-events-none bg-[#1E293B]" style={{ top: side === 'right' || side === 'left' ? `${triV - 8}px` : (side === 'above' ? '100%' : '-1px'), left: side === 'above' || side === 'below' ? `${triH - 8}px` : (side === 'left' ? '100%' : '-1px'), width: side === 'right' || side === 'left' ? '2px' : '16px', height: side === 'right' || side === 'left' ? '16px' : '2px', marginLeft: side === 'left' ? '-1px' : 0, marginTop: side === 'above' ? '-1px' : 0 }} />

                    <div className="p-5 font-sans">
                        <div className="flex items-center justify-between mb-3">
                            <span className="text-[#D4A843] text-[10px] uppercase tracking-[0.15em] font-bold">Step {stepIndex + 1} of {totalSteps}</span>
                            <button
                                onClick={replayAudio}
                                disabled={!audioSupported}
                                title={audioSupported ? 'Replay tutorial audio' : 'Audio not available for this language on this device'}
                                className={`flex items-center gap-2 px-2.5 py-1.5 rounded-xl border transition-colors active:scale-95 ${audioSupported ? 'cursor-pointer' : 'cursor-not-allowed opacity-40'} ${isPlaying ? 'bg-[#D4A843]/10 border-[#D4A843]/30' : 'bg-white/5 border-white/10 hover:bg-white/10'}`}
                            >
                                <div className={`w-5 h-5 rounded-full flex items-center justify-center ${isPlaying ? 'bg-gradient-to-br from-terracotta to-[#F5C842]' : 'bg-white/20'}`}>
                                    {isPlaying ? <VolumeX className="h-3 w-3 text-white" /> : <Volume2 className="h-3 w-3 text-white" />}
                                </div>
                                <div className="flex items-end gap-[1.5px] h-3">
                                    {[1, 2, 3, 4, 5].map((i) => (
                                        <div key={i} className="w-[1.5px] bg-white rounded-t-sm" style={{ height: isPlaying ? `${['40%', '80%', '100%', '60%', '30%'][i - 1]}` : '30%', transition: 'height 0.2s', opacity: isPlaying ? 1 : 0.5 }} />
                                    ))}
                                </div>
                            </button>
                        </div>

                        <h3 className="font-serif text-[18px] text-white font-bold leading-tight mb-3">{step.title[lang]}</h3>
                        <p className="text-[13.5px] text-white/75 leading-relaxed min-h-[84px]">{step.desc[lang]}</p>
                        <div className="h-px bg-white/10 my-4 w-full"></div>
                        <div className="flex items-center gap-3 bg-[#9A3412]/20 border border-[#9A3412]/35 rounded-lg px-3 py-2.5">
                            <div className="rounded-full bg-white/10 p-1 text-white"><Hand className="h-3.5 w-3.5" /></div>
                            <span className="text-[12.5px] text-white/95 font-semibold">{step.cta[lang]}</span>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}

