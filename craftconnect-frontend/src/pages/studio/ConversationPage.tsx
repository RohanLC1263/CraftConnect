import { useState, useRef } from 'react';
import { useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Mic, Volume2, Copy, ArrowLeft, Trash2, Play } from "lucide-react";
import { apiFetch } from "@/lib/api";

declare global {
    interface Window {
        conversationAudio?: HTMLAudioElement;
    }
}

export default function ConversationPage() {
    const { missionId } = useParams();
    const { t, i18n } = useTranslation();

    const [activeTab, setActiveTab] = useState("understand");

    const [incomingText, setIncomingText] = useState("");
    const [understoodResult, setUnderstoodResult] = useState<any>(null);
    const [isUnderstanding, setIsUnderstanding] = useState(false);

    const [replyDraft, setReplyDraft] = useState("");
    const [replyResult, setReplyResult] = useState<any>(null);
    const [isReplying, setIsReplying] = useState(false);

    const [isRecording, setIsRecording] = useState(false);
    const [recordingTimer, setRecordingTimer] = useState(0);
    const [audioBlob, setAudioBlob] = useState<Blob | null>(null);
    const [audioUrl, setAudioUrl] = useState<string | null>(null);

    const recorderRef = useRef<MediaRecorder | null>(null);
    const timerIntervalRef = useRef<any>(null);
    const chunksRef = useRef<Blob[]>([]);

    const languageLabels: Record<string, string> = {
        Hindi: t('interview.lang_hindi'),
        Kannada: t('interview.lang_kannada')
    };
    const selectedLanguage = i18n.language.toLowerCase().startsWith('hi') ? 'Hindi' : 'Kannada';

    const formatTimer = (seconds: number) => {
        const mins = Math.floor(seconds / 60);
        const secs = seconds % 60;
        return `${mins}:${secs.toString().padStart(2, '0')}`;
    };

    const handleUnderstand = async () => {
        if (!incomingText) return;
        setIsUnderstanding(true);
        try {
            const res = await apiFetch('/api/conversation/understand', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    text: incomingText,
                    target_language: selectedLanguage,
                    mission_id: missionId
                })
            });
            const data = await res.json();
            setUnderstoodResult(data);

            if (data.audio_url) {
                setTimeout(() => playAudio(data.audio_url), 500);
            }
        } catch (e) {
            console.error('Translation failed:', e);
        } finally {
            setIsUnderstanding(false);
        }
    };

    const handleReply = async () => {
        if (!replyDraft) return;
        setIsReplying(true);
        try {
            const res = await apiFetch('/api/conversation/reply', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    text: replyDraft,
                    source_language: selectedLanguage,
                    mission_id: missionId
                })
            });
            const data = await res.json();
            setReplyResult(data);
        } catch (e) {
            console.error('Reply generation failed:', e);
        } finally {
            setIsReplying(false);
        }
    };

    const startRecording = async () => {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });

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
                stream.getTracks().forEach((track) => track.stop());
            };

            recorder.start();
            setIsRecording(true);
            setRecordingTimer(0);

            timerIntervalRef.current = setInterval(() => {
                setRecordingTimer((prev) => {
                    if (prev >= 45) {
                        stopRecording();
                        return prev;
                    }
                    return prev + 1;
                });
            }, 1000);
        } catch (err) {
            console.error('Microphone permission denied or error:', err);
            alert(t('conversation.alert.microphone'));
        }
    };

    const stopRecording = () => {
        if (recorderRef.current && recorderRef.current.state === 'recording') {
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
            formData.append('audio', audioBlob, 'recording.webm');
            formData.append('source_language', selectedLanguage);
            formData.append('mission_id', missionId || 'temp');

            const res = await apiFetch('/api/conversation/transcribe', {
                method: 'POST',
                headers: {},
                body: formData as any
            });

            if (!res.ok) throw new Error(t('conversation.error.transcription_upload'));

            const data = await res.json();
            if (data.original_text) {
                setReplyDraft(data.original_text);
            }
        } catch (e) {
            console.error('Transcription failed:', e);
            alert(t('conversation.alert.transcription_failed'));
        } finally {
            setIsReplying(false);
        }
    };

    const playAudio = (url: string) => {
        if (!url) return;

        const currentAudio = window.conversationAudio;
        if (currentAudio) {
            currentAudio.pause();
            currentAudio.currentTime = 0;
        }

        const newAudio = new Audio(url.startsWith('http') ? url : url);
        window.conversationAudio = newAudio;

        newAudio.play().catch((e) => {
            console.error('Audio playback failed:', e);
        });
    };

    return (
        <div className="px-8 pt-8 pb-12 md:px-12 md:pt-8 md:pb-12"><div className="mx-auto max-w-4xl space-y-8">
            <div>
                <h1 className="text-3xl font-bold tracking-tight">{t('conversation.page_title')}</h1>
                <p className="text-muted-foreground mt-2">{t('conversation.page_subtitle')}</p>
            </div>

            <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-4">
                <TabsList className="grid w-full grid-cols-2">
                    <TabsTrigger value="understand">{t('conversation.tabs.understand')}</TabsTrigger>
                    <TabsTrigger value="reply">{t('conversation.tabs.reply')}</TabsTrigger>
                </TabsList>

                <TabsContent value="understand" className="space-y-4">
                    <Card>
                        <CardHeader>
                            <CardTitle>{t('conversation.understand.card_title')}</CardTitle>
                        </CardHeader>
                        <CardContent className="space-y-4">
                            <Textarea
                                placeholder={t('conversation.understand.placeholder')}
                                value={incomingText}
                                onChange={(e) => setIncomingText(e.target.value)}
                                rows={4}
                            />
                            <div className="flex gap-4">
                                <Button onClick={handleUnderstand} disabled={isUnderstanding || !incomingText}>
                                    {isUnderstanding
                                        ? t('conversation.understand.translating')
                                        : t('conversation.understand.translate_to', { language: languageLabels[selectedLanguage] || selectedLanguage })}
                                </Button>
                            </div>
                        </CardContent>
                    </Card>

                    {understoodResult && (
                        <Card className="bg-muted/50">
                            <CardHeader>
                                <CardTitle className="flex justify-between items-center">
                                    <span>{t('conversation.understand.translation_title', { language: understoodResult.target_language })}</span>
                                    {understoodResult.audio_url && (
                                        <Button variant="outline" size="sm" onClick={() => playAudio(understoodResult.audio_url)}>
                                            <Volume2 className="h-4 w-4 mr-2" />
                                            {t('conversation.common.listen')}
                                        </Button>
                                    )}
                                </CardTitle>
                            </CardHeader>
                            <CardContent className="space-y-4">
                                <p className="text-lg font-medium leading-relaxed">{understoodResult.translated_text}</p>
                                <div className="flex gap-2 text-sm text-muted-foreground">
                                    <span className="px-2 py-1 bg-background rounded border">
                                        {t('conversation.common.tone')}: {understoodResult.metadata?.tone}
                                    </span>
                                    <span className="px-2 py-1 bg-background rounded border">
                                        {t('conversation.common.intent')}: {understoodResult.metadata?.intent}
                                    </span>
                                </div>
                            </CardContent>
                        </Card>
                    )}
                </TabsContent>

                <TabsContent value="reply" className="space-y-4">
                    <Card>
                        <CardHeader>
                            <CardTitle>{t('conversation.reply.card_title')}</CardTitle>
                            <CardDescription>{t('conversation.reply.description')}</CardDescription>
                        </CardHeader>
                        <CardContent className="space-y-4">
                            <Textarea
                                placeholder={t('conversation.reply.placeholder')}
                                value={replyDraft}
                                onChange={(e) => setReplyDraft(e.target.value)}
                                rows={4}
                            />
                            <div className="flex gap-4">
                                <Button onClick={handleReply} disabled={isReplying || isRecording || !replyDraft}>
                                    {isReplying ? t('conversation.reply.refining') : t('conversation.reply.convert')}
                                </Button>

                                {!audioUrl ? (
                                    <Button
                                        variant={isRecording ? 'destructive' : 'outline'}
                                        onClick={isRecording ? stopRecording : startRecording}
                                        disabled={isReplying}
                                        title={isRecording ? t('conversation.reply.stop_recording') : t('conversation.reply.voice_input')}
                                        className="relative transition-all"
                                    >
                                        {isRecording && (
                                            <span className="absolute -top-1 -right-1 flex h-3 w-3">
                                                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-400 opacity-75"></span>
                                                <span className="relative inline-flex rounded-full h-3 w-3 bg-red-500"></span>
                                            </span>
                                        )}
                                        <Mic className={`h-4 w-4 mr-2 ${isRecording ? 'animate-pulse' : ''}`} />
                                        {isRecording ? formatTimer(recordingTimer) : t('conversation.reply.voice_input')}
                                    </Button>
                                ) : (
                                    <div className="flex gap-2 items-center">
                                        <Button variant="outline" size="sm" onClick={() => playAudio(audioUrl)}>
                                            <Play className="h-4 w-4 mr-2" /> {t('conversation.common.listen')}
                                        </Button>
                                        <Button variant="secondary" size="sm" onClick={handleTranscribe} disabled={isReplying}>
                                            {isReplying ? t('conversation.reply.transcribing') : t('conversation.reply.transcribe')}
                                        </Button>
                                        <Button variant="ghost" size="icon" onClick={clearRecording} title={t('conversation.reply.discard_recording')}>
                                            <Trash2 className="h-4 w-4 text-destructive" />
                                        </Button>
                                    </div>
                                )}
                            </div>
                        </CardContent>
                    </Card>

                    {replyResult && (
                        <Card className="border-green-200 bg-green-50/20">
                            <CardHeader>
                                <CardTitle className="flex justify-between items-center">
                                    <span>{t('conversation.reply.final_title')}</span>
                                    <Button variant="outline" size="sm" onClick={() => navigator.clipboard.writeText(replyResult.final_english_text)}>
                                        <Copy className="h-4 w-4 mr-2" />
                                        {t('conversation.common.copy')}
                                    </Button>
                                </CardTitle>
                            </CardHeader>
                            <CardContent className="space-y-4">
                                <div className="p-4 bg-background rounded-md border shadow-sm">
                                    <p className="text-lg text-foreground">{replyResult.final_english_text}</p>
                                </div>
                                <p className="text-sm text-muted-foreground italic">
                                    {t('conversation.reply.note')}: {replyResult.metadata?.notes}
                                </p>
                            </CardContent>
                        </Card>
                    )}
                </TabsContent>
            </Tabs>

            <div className="flex justify-between pt-8">
                <Button variant="ghost" onClick={() => window.history.back()}>
                    <ArrowLeft className="mr-2 h-4 w-4" /> {t('conversation.common.back')}
                </Button>
            </div>
        </div>
        </div>
    );
}



