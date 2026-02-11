import { useState, useRef } from 'react';
import { useParams } from 'react-router-dom';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Mic, Volume2, Copy, ArrowLeft, Trash2, Play } from "lucide-react";
import { ExplainToolbar } from "@/components/ui/ExplainToolbar";
import { apiFetch } from "@/lib/api";


declare global {
    interface Window {
        conversationAudio?: HTMLAudioElement;
    }
}

export default function ConversationPage() {
    const { missionId } = useParams();

    const [activeTab, setActiveTab] = useState("understand");

    // Understand State - target language defaults to user's preferred language
    const [incomingText, setIncomingText] = useState("");
    const [targetLang, setTargetLang] = useState('Kannada'); // Default to Kannada
    const [understoodResult, setUnderstoodResult] = useState<any>(null);
    const [isUnderstanding, setIsUnderstanding] = useState(false);

    // Reply State - source language defaults to user's preferred language
    const [replyDraft, setReplyDraft] = useState("");
    const [replyResult, setReplyResult] = useState<any>(null);
    const [isReplying, setIsReplying] = useState(false);
    const [sourceLang, setSourceLang] = useState('Kannada'); // Default to Kannada

    /* P0-User-Request: Default to Kannada, do not auto-switch based on UI language for now
    // Update defaults when language preference changes
    useEffect(() => {
        const newLangName = LANGUAGE_CODE_TO_NAME[i18n.language] || 'Hindi';
        if (newLangName !== 'English') {
            setTargetLang(newLangName);
            setSourceLang(newLangName);
        }
    }, [i18n.language]);
    */

    const handleUnderstand = async () => {
        if (!incomingText) return;
        setIsUnderstanding(true);
        try {
            // API call with user-selected target language
            // Uses apiFetch to handle Base URL and Auth headers automatically
            const res = await apiFetch("/api/conversation/understand", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    text: incomingText,
                    target_language: targetLang,
                    mission_id: missionId
                })
            });
            const data = await res.json();
            console.log("Understand API Response:", data); // Debug log
            setUnderstoodResult(data);

            // Auto-play audio if available (User Request)
            if (data.audio_url) {
                // Short delay to allow UI to update
                setTimeout(() => playAudio(data.audio_url), 500);
            }

        } catch (e) {
            console.error("Translation failed:", e);
        } finally {
            setIsUnderstanding(false);
        }
    };

    const handleReply = async () => {
        if (!replyDraft) return;
        setIsReplying(true);
        try {
            const res = await apiFetch("/api/conversation/reply", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    text: replyDraft,
                    source_language: sourceLang,
                    mission_id: missionId
                })
            });
            const data = await res.json();
            console.log("Reply API Response:", data); // Debug log
            setReplyResult(data);
        } catch (e) {
            console.error("Reply generation failed:", e);
        } finally {
            setIsReplying(false);
        }
    };

    // Voice Input State
    // Voice Input State
    const [isRecording, setIsRecording] = useState(false);
    const [recordingTimer, setRecordingTimer] = useState(0);
    const [audioBlob, setAudioBlob] = useState<Blob | null>(null);
    const [audioUrl, setAudioUrl] = useState<string | null>(null);

    // Better to use useRef for mutable non-render objects
    const recorderRef = useRef<MediaRecorder | null>(null);
    const timerIntervalRef = useRef<any>(null); // Use any to avoid NodeJS type issues in browser env
    const chunksRef = useRef<Blob[]>([]);

    const formatTimer = (seconds: number) => {
        const mins = Math.floor(seconds / 60);
        const secs = seconds % 60;
        return `${mins}:${secs.toString().padStart(2, '0')}`;
    };

    const startRecording = async () => {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });

            // Prefer webm/opus for efficiency, fallback to default
            let options = {};
            if (MediaRecorder.isTypeSupported('audio/webm;codecs=opus')) {
                options = { mimeType: 'audio/webm;codecs=opus' };
            } else if (MediaRecorder.isTypeSupported('audio/webm')) {
                options = { mimeType: 'audio/webm' };
            }

            const recorder = new MediaRecorder(stream, options);
            recorderRef.current = recorder;
            chunksRef.current = [];

            recorder.ondataavailable = (e) => {
                if (e.data.size > 0) {
                    chunksRef.current.push(e.data);
                }
            };

            recorder.onstop = () => {
                const blob = new Blob(chunksRef.current, { type: 'audio/webm' });
                setAudioBlob(blob);
                setAudioUrl(URL.createObjectURL(blob));

                // Stop all tracks to release mic
                stream.getTracks().forEach(track => track.stop());
            };

            recorder.start();
            setIsRecording(true);
            setRecordingTimer(0);

            // Timer for UI and Auto-stop
            timerIntervalRef.current = setInterval(() => {
                setRecordingTimer(prev => {
                    if (prev >= 45) { // 45s hard limit
                        stopRecording();
                        return prev;
                    }
                    return prev + 1;
                });
            }, 1000);

        } catch (err) {
            console.error("Microphone permission denied or error:", err);
            alert("Could not access microphone. Please check permissions.");
        }
    };

    const stopRecording = () => {
        if (recorderRef.current && recorderRef.current.state === "recording") {
            recorderRef.current.stop();
        }
        if (timerIntervalRef.current) {
            clearInterval(timerIntervalRef.current);
        }
        setIsRecording(false);
    };

    const clearRecording = () => {
        setAudioBlob(null);
        setAudioUrl(null);
    };

    const handleTranscribe = async () => {
        if (!audioBlob) return;
        setIsReplying(true);
        try {
            const formData = new FormData();
            formData.append("audio", audioBlob, "recording.webm");
            formData.append("source_language", sourceLang);
            formData.append("mission_id", missionId || "temp");

            const res = await apiFetch("/api/conversation/transcribe", {
                method: "POST",
                headers: {},
                body: formData as any
            });

            if (!res.ok) throw new Error("Transcription upload failed");

            const data = await res.json();
            console.log("Transcribe Response:", data);

            if (data.original_text) {
                setReplyDraft(data.original_text);
                // Optional: Clear audio after successful transcription to declutter?
                // Or leave it for reference? User flow suggests "after voice input is converted".
                // I'll leave it visible so they can play it back if the text is wrong.
            }
            // Note: replyResult is NOT set here because we haven't converted to English yet.

        } catch (e) {
            console.error("Transcription failed:", e);
            alert("Transcription failed. Please try again or type manually.");
        } finally {
            setIsReplying(false);
        }
    };

    const playAudio = (url: string) => {
        if (!url) return;

        console.log("Playing audio from:", url);
        // Use relative URL to leverage Vite proxy (handles /data -> backend)
        const fullUrl = url.startsWith('http') ? url : url;

        // Stop currently playing audio if any
        const currentAudio = window.conversationAudio;
        if (currentAudio) {
            currentAudio.pause();
            currentAudio.currentTime = 0;
        }

        const newAudio = new Audio(fullUrl);
        window.conversationAudio = newAudio; // Store globally to prevent Garbage Collection issues

        newAudio.play().catch(e => {
            console.error("Audio playback failed (Autoplay blocked?):", e);
            // If autoplay is blocked, we rely on the user clicking the "Listen" button which is now rendered.
        });
    };

    return (
        <div className="container mx-auto max-w-4xl p-6 space-y-8">
            <div>
                <h1 className="text-3xl font-bold tracking-tight">Conversation Assistant</h1>
                <p className="text-muted-foreground mt-2">
                    Translate customer messages and draft professional replies.
                </p>
            </div>

            <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-4">
                <TabsList className="grid w-full grid-cols-2">
                    <TabsTrigger value="understand">Incoming Message (Customer)</TabsTrigger>
                    <TabsTrigger value="reply">Outgoing Reply (Artisan)</TabsTrigger>
                </TabsList>

                {/* UNDERSTAND TAB */}
                <TabsContent value="understand" className="space-y-4">
                    <Card>
                        <CardHeader>
                            <CardTitle>Customer's Message (English)</CardTitle>
                        </CardHeader>
                        <CardContent className="space-y-4">
                            <Textarea
                                placeholder="Paste the English message here..."
                                value={incomingText}
                                onChange={(e) => setIncomingText(e.target.value)}
                                rows={4}
                            />
                            <div className="flex gap-4">
                                <select
                                    className="p-2 border rounded bg-background"
                                    value={targetLang}
                                    onChange={(e) => setTargetLang(e.target.value)}
                                >
                                    <option value="Hindi">Hindi (हिंदी)</option>
                                    <option value="Kannada">Kannada (ಕನ್ನಡ)</option>
                                </select>
                                <Button onClick={handleUnderstand} disabled={isUnderstanding || !incomingText}>
                                    {isUnderstanding ? "Translating..." : `Translate to ${targetLang}`}
                                </Button>
                            </div>
                        </CardContent>
                    </Card>


                    {understoodResult && (
                        <Card className="bg-muted/50">
                            <CardHeader>
                                <CardTitle className="flex justify-between items-center">
                                    <span>Translation ({understoodResult.target_language})</span>
                                    {understoodResult.audio_url && (
                                        <Button variant="outline" size="sm" onClick={() => playAudio(understoodResult.audio_url)}>
                                            <Volume2 className="h-4 w-4 mr-2" />
                                            Listen
                                        </Button>
                                    )}
                                </CardTitle>
                            </CardHeader>
                            <CardContent className="space-y-4">
                                <p className="text-lg font-medium leading-relaxed">
                                    {understoodResult.translated_text}
                                </p>
                                <div className="flex gap-2 text-sm text-muted-foreground">
                                    <span className="px-2 py-1 bg-background rounded border">
                                        Tone: {understoodResult.metadata?.tone}
                                    </span>
                                    <span className="px-2 py-1 bg-background rounded border">
                                        Intent: {understoodResult.metadata?.intent}
                                    </span>
                                </div>
                            </CardContent>
                        </Card>
                    )}
                </TabsContent>

                {/* REPLY TAB */}
                <TabsContent value="reply" className="space-y-4">
                    <Card>
                        <CardHeader>
                            <CardTitle>Your Reply (Hindi / Kannada)</CardTitle>
                            <CardDescription>
                                We'll polish it into professional English for you.
                            </CardDescription>
                        </CardHeader>
                        <CardContent className="space-y-4">
                            <Textarea
                                placeholder="Apna reply yahan likhein..."
                                value={replyDraft}
                                onChange={(e) => setReplyDraft(e.target.value)}
                                rows={4}
                            />
                            <div className="flex gap-4">
                                <select
                                    className="p-2 border rounded"
                                    value={sourceLang}
                                    onChange={(e) => setSourceLang(e.target.value)}
                                >
                                    <option value="Hindi">Hindi</option>
                                    <option value="Kannada">Kannada</option>
                                </select>
                                <Button onClick={handleReply} disabled={isReplying || isRecording || !replyDraft}>
                                    {isReplying ? "Refining..." : "Convert to English"}
                                </Button>

                                {/* Voice Input & Review Logic */}
                                {!audioUrl ? (
                                    <Button
                                        variant={isRecording ? "destructive" : "outline"}
                                        onClick={isRecording ? stopRecording : startRecording}
                                        disabled={isReplying}
                                        title={isRecording ? "Stop Recording" : "Voice Input"}
                                        className="relative transition-all"
                                    >
                                        {isRecording && (
                                            <span className="absolute -top-1 -right-1 flex h-3 w-3">
                                                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-400 opacity-75"></span>
                                                <span className="relative inline-flex rounded-full h-3 w-3 bg-red-500"></span>
                                            </span>
                                        )}
                                        <Mic className={`h-4 w-4 mr-2 ${isRecording ? "animate-pulse" : ""}`} />
                                        {isRecording ? formatTimer(recordingTimer) : "Voice Input"}
                                    </Button>
                                ) : (
                                    <div className="flex gap-2 items-center">
                                        <Button variant="outline" size="sm" onClick={() => playAudio(audioUrl)}>
                                            <Play className="h-4 w-4 mr-2" /> Listen
                                        </Button>
                                        <Button variant="secondary" size="sm" onClick={handleTranscribe} disabled={isReplying}>
                                            {isReplying ? "Transcribing..." : "Transcribe"}
                                        </Button>
                                        <Button variant="ghost" size="icon" onClick={clearRecording} title="Discard Recording">
                                            <Trash2 className="h-4 w-4 text-destructive" />
                                        </Button>
                                    </div>
                                )}
                            </div>
                            {/* Hidden audio element for playback if needed, though we use auto-play */}
                        </CardContent>
                    </Card>

                    {replyResult && (
                        <Card className="border-green-200 bg-green-50/20">
                            <CardHeader>
                                <CardTitle className="flex justify-between items-center">
                                    <span>Final English Reply</span>
                                    <Button variant="outline" size="sm" onClick={() => navigator.clipboard.writeText(replyResult.final_english_text)}>
                                        <Copy className="h-4 w-4 mr-2" />
                                        Copy
                                    </Button>
                                </CardTitle>
                            </CardHeader>
                            <CardContent className="space-y-4">
                                <div className="p-4 bg-background rounded-md border shadow-sm">
                                    <p className="text-lg text-foreground">
                                        {replyResult.final_english_text}
                                    </p>
                                </div>
                                {/* Explanation Tools */}
                                <ExplainToolbar text={replyResult.final_english_text} />
                                <p className="text-sm text-muted-foreground italic">
                                    Note: {replyResult.metadata?.notes}
                                </p>
                            </CardContent>
                        </Card>

                    )}
                </TabsContent>
            </Tabs>

            {/* Quick Navigation */}
            <div className="flex justify-between pt-8">
                <Button variant="ghost" onClick={() => window.history.back()}>
                    <ArrowLeft className="mr-2 h-4 w-4" /> Back
                </Button>
            </div>
        </div>
    );
}
