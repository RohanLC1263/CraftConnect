import { useState, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import { Button } from "@/components/ui/button";
import { HelpCircle, Volume2, ShieldCheck, Loader2 } from "lucide-react";
import {
    Popover,
    PopoverContent,
    PopoverTrigger,
} from "@/components/ui/popover";

// Language code to name mapping (for LLM prompts)
const LANG_CODE_TO_NAME: Record<string, string> = {
    'en': 'English',
    'hi': 'Hindi',
    'kn': 'Kannada'
};

// Language code for TTS voice selection
const LANG_CODE_TO_TTS: Record<string, string> = {
    'en': 'en',
    'hi': 'hi',
    'kn': 'kn'
};

interface ExplainToolbarProps {
    text: string;
    className?: string;
}

/**
 * ExplainToolbar - Read-only explanation tools for artisans
 * 
 * Phase 3.3: Explain, Read, Safety Check
 * Phase 3.4: Audio playback for explanations and safety analysis
 */
export function ExplainToolbar({ text, className = "" }: ExplainToolbarProps) {
    const { i18n } = useTranslation();
    const [explanation, setExplanation] = useState<string | null>(null);
    const [safetyAnalysis, setSafetyAnalysis] = useState<string | null>(null);
    const [isExplaining, setIsExplaining] = useState(false);
    const [isChecking, setIsChecking] = useState(false);
    const [isPlayingSource, setIsPlayingSource] = useState(false);
    const [isPlayingExplanation, setIsPlayingExplanation] = useState(false);
    const [isPlayingSafety, setIsPlayingSafety] = useState(false);

    // Audio refs for cleanup
    const audioRef = useRef<HTMLAudioElement | null>(null);

    const preferredLang = i18n.language || 'en';
    const targetLangName = LANG_CODE_TO_NAME[preferredLang] || 'Hindi';
    const ttsLangCode = LANG_CODE_TO_TTS[preferredLang] || 'en';

    // Stop any playing audio
    const stopAudio = () => {
        if (audioRef.current) {
            audioRef.current.pause();
            audioRef.current = null;
        }
        setIsPlayingSource(false);
        setIsPlayingExplanation(false);
        setIsPlayingSafety(false);
    };

    // Generic TTS playback function
    const playTTS = async (
        textToRead: string,
        language: string,
        setPlaying: (v: boolean) => void
    ) => {
        stopAudio(); // Stop any previous audio
        setPlaying(true);

        try {
            const res = await fetch(`${import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'}/api/explain/tts`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ text: textToRead, language })
            });
            const data = await res.json();

            if (data.audio_url) {
                const audio = new Audio(`${import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'}` + data.audio_url);
                audioRef.current = audio;
                audio.onended = () => {
                    setPlaying(false);
                    audioRef.current = null;
                };
                audio.onerror = () => {
                    setPlaying(false);
                    audioRef.current = null;
                };
                audio.play();
            } else {
                setPlaying(false);
            }
        } catch (e) {
            console.error("TTS error:", e);
            setPlaying(false);
        }
    };

    const handleExplain = async () => {
        if (!text) return;
        setIsExplaining(true);
        setExplanation(null);

        try {
            const res = await fetch(`${import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'}/api/explain/text`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    text,
                    target_language: targetLangName === 'English' ? 'Hindi' : targetLangName
                })
            });
            const data = await res.json();
            setExplanation(data.explanation || "Could not generate explanation.");
        } catch (e) {
            setExplanation("Error: Could not connect to server.");
        } finally {
            setIsExplaining(false);
        }
    };

    const handleSafetyCheck = async () => {
        if (!text) return;
        setIsChecking(true);
        setSafetyAnalysis(null);

        try {
            const res = await fetch(`${import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'}/api/explain/safety`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    text,
                    target_language: targetLangName === 'English' ? 'Hindi' : targetLangName
                })
            });
            const data = await res.json();
            setSafetyAnalysis(data.analysis || "Could not analyze.");
        } catch (e) {
            setSafetyAnalysis("Error: Could not connect to server.");
        } finally {
            setIsChecking(false);
        }
    };

    // Read source English text aloud
    const handleReadSource = () => playTTS(text, "en", setIsPlayingSource);

    // Read explanation in native language
    const handleReadExplanation = () => {
        if (!explanation) return;
        // Use native language for explanation audio
        const lang = targetLangName === 'English' ? 'hi' : ttsLangCode;
        playTTS(explanation, lang, setIsPlayingExplanation);
    };

    // Read safety analysis in native language
    const handleReadSafety = () => {
        if (!safetyAnalysis) return;
        const lang = targetLangName === 'English' ? 'hi' : ttsLangCode;
        playTTS(safetyAnalysis, lang, setIsPlayingSafety);
    };

    return (
        <div className={`flex items-center gap-2 ${className}`}>
            {/* Explain This */}
            <Popover>
                <PopoverTrigger asChild>
                    <Button
                        variant="outline"
                        size="sm"
                        onClick={handleExplain}
                        disabled={isExplaining || !text}
                        className="gap-1"
                    >
                        {isExplaining ? (
                            <Loader2 className="h-4 w-4 animate-spin" />
                        ) : (
                            <HelpCircle className="h-4 w-4" />
                        )}
                        <span className="hidden sm:inline">Explain</span>
                    </Button>
                </PopoverTrigger>
                {explanation && (
                    <PopoverContent className="w-80 text-sm">
                        <div className="space-y-2">
                            <div className="flex items-center justify-between">
                                <h4 className="font-medium text-muted-foreground">
                                    Explanation ({targetLangName})
                                </h4>
                                {/* Phase 3.4: Listen to explanation */}
                                <Button
                                    variant="ghost"
                                    size="sm"
                                    onClick={handleReadExplanation}
                                    disabled={isPlayingExplanation}
                                    className="h-7 w-7 p-0"
                                    title="Listen to explanation"
                                >
                                    {isPlayingExplanation ? (
                                        <Loader2 className="h-4 w-4 animate-spin" />
                                    ) : (
                                        <Volume2 className="h-4 w-4" />
                                    )}
                                </Button>
                            </div>
                            <p className="leading-relaxed">{explanation}</p>
                        </div>
                    </PopoverContent>
                )}
            </Popover>

            {/* Read Source Aloud */}
            <Button
                variant="outline"
                size="sm"
                onClick={handleReadSource}
                disabled={isPlayingSource || !text}
                className="gap-1"
            >
                {isPlayingSource ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                    <Volume2 className="h-4 w-4" />
                )}
                <span className="hidden sm:inline">Read</span>
            </Button>

            {/* Safety Check */}
            <Popover>
                <PopoverTrigger asChild>
                    <Button
                        variant="outline"
                        size="sm"
                        onClick={handleSafetyCheck}
                        disabled={isChecking || !text}
                        className="gap-1"
                    >
                        {isChecking ? (
                            <Loader2 className="h-4 w-4 animate-spin" />
                        ) : (
                            <ShieldCheck className="h-4 w-4" />
                        )}
                        <span className="hidden sm:inline">Safe?</span>
                    </Button>
                </PopoverTrigger>
                {safetyAnalysis && (
                    <PopoverContent className="w-80 text-sm">
                        <div className="space-y-2">
                            <div className="flex items-center justify-between">
                                <h4 className="font-medium text-muted-foreground">
                                    Safety Analysis ({targetLangName})
                                </h4>
                                {/* Phase 3.4: Listen to safety analysis */}
                                <Button
                                    variant="ghost"
                                    size="sm"
                                    onClick={handleReadSafety}
                                    disabled={isPlayingSafety}
                                    className="h-7 w-7 p-0"
                                    title="Listen to analysis"
                                >
                                    {isPlayingSafety ? (
                                        <Loader2 className="h-4 w-4 animate-spin" />
                                    ) : (
                                        <Volume2 className="h-4 w-4" />
                                    )}
                                </Button>
                            </div>
                            <p className="leading-relaxed whitespace-pre-wrap">{safetyAnalysis}</p>
                        </div>
                    </PopoverContent>
                )}
            </Popover>
        </div>
    );
}
