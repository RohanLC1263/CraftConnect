/**
 * InterviewPage Component
 * 
 * Manages the sequential voice interview flow for product customization.
 * Implements strict state machine to enforce sequential question answering.
 * 
 * CRITICAL: Questions must be answered in order. No skipping allowed.
 */

import { useState, useEffect, useRef } from 'react';
import { useNavigate, useSearchParams, useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { apiFetch } from '@/lib/api';
import { useAuth } from '@/contexts/AuthContext';
import { AlertTriangle, Palette, FileText, Sparkles, RotateCcw, CheckCircle2, Trash2, PartyPopper } from 'lucide-react';
import { useStudio } from '@/contexts/StudioContext';

// Child components
import ProgressIndicator from '../../components/interview/ProgressIndicator';
import QuestionDisplay from '../../components/interview/QuestionDisplay';


import ProcessingOverlay from '../../components/interview/ProcessingOverlay';

// ========================================
// Types & Interfaces
// ========================================

type InterviewState =
    | 'initializing'        // Loading session
    | 'playing_question'    // Auto-playing question audio
    | 'ready_to_record'     // Waiting for artisan to record
    | 'recording'           // Actively recording
    | 'processing'          // Transcribing + translating (BLOCKING)
    | 'reviewing'           // Showing transcription for validation
    | 'completed';          // All questions answered

interface QuestionData {
    index: number;
    id: string;
    text_native: string;
    text_english: string;
    audio_url: string;
    category: string;
}

interface AnswerData {
    native: string;
    english: string;
    confidence: number;
}

interface InterviewStateData {
    currentState: InterviewState;
    sessionId: string | null;
    language: 'hi' | 'kn' | 'en';

    currentQuestion: QuestionData | null;
    currentAnswer: AnswerData | null;
    nextQuestionData: QuestionData | null;

    isRecording: boolean;
    recordingDuration: number;
    audioBlob: Blob | null;

    progress: {
        current: number;
        total: number;
        answered: number;
    };

    error: string | null;
    isRetryRequired: boolean;
    isProcessing: boolean;
    processingMessage?: string;
    isAudioPlaying: boolean;
}

interface InterviewPageProps {
    language?: 'hi' | 'kn' | 'en';
    missionId?: string;
}

// ========================================
// State Transition Rules
// ========================================

const ALLOWED_TRANSITIONS: Record<InterviewState, InterviewState[]> = {
    'initializing': ['playing_question'],
    'playing_question': ['ready_to_record', 'recording', 'processing', 'reviewing'],
    'ready_to_record': ['recording'],
    'recording': ['processing'],
    'processing': ['reviewing', 'ready_to_record'],
    'reviewing': ['playing_question', 'ready_to_record', 'completed'],
    'completed': []
};

// ========================================
// Main Component
// ========================================

export default function InterviewPage({
    missionId: propMissionId
}: InterviewPageProps) {

    const navigate = useNavigate();
    const { t, i18n } = useTranslation();
    const params = useParams<{ missionId: string }>();
    const [searchParams] = useSearchParams();
    const { user } = useAuth();
    const requestedLanguage = (() => {
        const queryLanguage = searchParams.get('language');
        if (queryLanguage === 'hi' || queryLanguage === 'kn' || queryLanguage === 'en') return queryLanguage;
        const lang = i18n.language.toLowerCase();
        if (lang.startsWith('hi')) return 'hi';
        if (lang.startsWith('kn')) return 'kn';
        return 'en';
    })();

    // Get missionId from props or URL params
    const missionId = propMissionId || params.missionId;

    // Connect to Studio Context for state sync
    let studioRefetch: (() => Promise<void>) | undefined;
    try {
        const studio = useStudio();
        studioRefetch = studio.refetch;
    } catch (e) {
        // useStudio might fail if InterviewPage is used outside StudioProvider
        // This is a fallback
        console.warn('InterviewPage used outside StudioProvider');
    }

    // ========================================
    // State Management
    // ========================================

    const [state, setState] = useState<InterviewStateData>({
        currentState: 'initializing',
        sessionId: null,
        language: requestedLanguage,
        currentQuestion: null,
        currentAnswer: null,
        nextQuestionData: null,
        isRecording: false,
        recordingDuration: 0,
        audioBlob: null,
        progress: {
            current: 0,
            total: 5,
            answered: 0
        },
        error: null,
        isRetryRequired: false,
        isProcessing: false,
        processingMessage: '',
        isAudioPlaying: false
    });

    // Refs
    const audioRef = useRef<HTMLAudioElement | null>(null);
    const mediaRecorderRef = useRef<MediaRecorder | null>(null);
    const audioChunksRef = useRef<Blob[]>([]);
    const recordingTimerRef = useRef<ReturnType<typeof setInterval> | null>(null);
    const autoStopTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
    const recordingStartTimeRef = useRef<number>(0);
    const currentStateRef = useRef<InterviewState>(state.currentState);
    const initInFlightRef = useRef(false);
    const lastInitKeyRef = useRef<string | null>(null);

    // Keep ref in sync with state for async access
    useEffect(() => {
        currentStateRef.current = state.currentState;
    }, [state.currentState]);

    // ========================================
    // State Transition Logic
    // ========================================

    const transitionState = (newState: InterviewState) => {
        const currentState = currentStateRef.current;

        // No-op for self transition
        if (currentState === newState) {
            return;
        }

        // Validate transition
        if (!ALLOWED_TRANSITIONS[currentState].includes(newState)) {
            console.error(
                `Invalid state transition: ${currentState} -> ${newState}`
            );
            return;
        }

        // Update state
        setState(prev => ({
            ...prev,
            currentState: newState
        }));

        console.log(`State transition: ${currentState} -> ${newState}`);
    };

    // ========================================
    // Core Interview Methods
    // ========================================

    const initializeInterview = async (lang: 'hi' | 'kn' | 'en' = state.language) => {
        try {
            setState(prev => ({ ...prev, currentState: 'initializing', error: null }));

            const params = new URLSearchParams();
            params.append('language', lang);
            if (user?.id) {
                params.append('artisan_id', user.id);
            }

            const res = await apiFetch('/api/interview/initialize', {
                method: 'POST',
                headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
                body: params,
            });
            if (!res.ok) {
                const detail = await res.text().catch(() => '');
                throw new Error(detail || t('interview.error.start'));
            }
            const data = await res.json();

            setState(prev => ({
                ...prev,
                sessionId: data.session_id,
                language: lang,
                currentQuestion: data.current_question,
                progress: {
                    current: 1,
                    total: data.total_questions,
                    answered: 0
                }
            }));

            // Transition to playing question
            transitionState('playing_question');

            // Auto-play removed as per user request
            // playQuestionAudio(data.current_question.audio_url);

        } catch (error) {
            console.error('Failed to initialize interview:', error);
            setState(prev => ({
                ...prev,
                error: t('interview.error.start_retry')
            }));
        }
    };

    const resumeInterview = async (sessionId: string) => {
        try {
            const res = await apiFetch(`/api/interview/current/${sessionId}`);
            if (!res.ok) {
                const detail = await res.text().catch(() => '');
                throw new Error(detail || t('interview.error.resume'));
            }
            const data = await res.json();

            if (data.status === 'completed') {
                if (missionId) {
                    navigate(`/studio/${missionId}/draft`);
                } else {
                    navigate('/studio');
                }
                return;
            }

            setState(prev => ({
                ...prev,
                sessionId: data.session_id,
                currentQuestion: data.current_question,
                progress: data.progress,
                currentState: 'ready_to_record'
            }));

        } catch (error) {
            console.error('Failed to resume interview:', error);
            initializeInterview();
        }
    };

    const playQuestionAudio = (audioUrl: string) => {
        // Stop any existing audio
        if (audioRef.current) {
            audioRef.current.pause();
            audioRef.current.currentTime = 0;
            audioRef.current = null;
        }

        setState(prev => ({ ...prev, isAudioPlaying: true, error: null }));

        // Construct proper audio URL
        // Backend serves audio at /api/interview/audio/questions/{filename}
        // but the agent returns /audio/questions/{filename}
        // So we need to prepend /api/interview
        const fullAudioUrl = audioUrl.startsWith('http')
            ? audioUrl
            : audioUrl.startsWith('/api/interview')
                ? `${window.location.origin}${audioUrl}`
                : `${window.location.origin}/api/interview${audioUrl}`;

        console.log('Attempting to play audio from:', fullAudioUrl);

        const audio = new Audio(fullAudioUrl);
        audioRef.current = audio;

        audio.play().catch(err => {
            // Ignore "interrupted by pause" error which happens during rapid toggling
            if (err.name === 'AbortError' || err.message.includes('interrupted')) {
                return;
            }

            console.error('Audio play failed caught error:', err);
            // Don't show error immediately for autoplay block, let user click retry
            if (err.name !== 'NotAllowedError') {
                setState(prev => ({
                    ...prev,
                    isAudioPlaying: false,
                    error: t('interview.error.play_audio', { message: err.message })
                }));
            } else {
                console.warn('Autoplay blocked. User interaction required.');
                setState(prev => ({ ...prev, isAudioPlaying: false }));
            }
            transitionState('ready_to_record');
        });

        audio.onended = () => {
            console.log('Audio playback ended successfully');
            setState(prev => ({ ...prev, isAudioPlaying: false }));
            transitionState('ready_to_record');
        };

        audio.onerror = (e) => {
            // @ts-ignore
            const err = e.target?.error;
            console.error('Audio object error:', err, 'Code:', err?.code, 'Message:', err?.message);
            setState(prev => ({
                ...prev,
                isAudioPlaying: false,
                error: t('interview.error.audio_load', { code: err?.code ?? 'unknown' })
            }));
            transitionState('ready_to_record');
        };
    };

    const replayQuestionAudio = () => {
        if (state.currentQuestion) {
            playQuestionAudio(state.currentQuestion.audio_url);
        }
    };

    const startRecording = async () => {
        try {
            if (state.currentState === 'processing' || state.isProcessing) return;

            const stream = await navigator.mediaDevices.getUserMedia({
                audio: {
                    echoCancellation: true,
                    noiseSuppression: true,
                    autoGainControl: true
                }
            });

            const mediaRecorder = new MediaRecorder(stream, {
                mimeType: 'audio/webm'
            });

            mediaRecorderRef.current = mediaRecorder;
            audioChunksRef.current = [];

            mediaRecorder.ondataavailable = (event) => {
                if (event.data.size > 0) {
                    audioChunksRef.current.push(event.data);
                }
            };

            mediaRecorder.onstop = handleRecordingStop;

            mediaRecorder.start();

            // Set start time immediately
            recordingStartTimeRef.current = Date.now();

            setState(prev => ({
                ...prev,
                isRecording: true,
                recordingDuration: 0,
                error: null
            }));
            transitionState('recording');

            // Start timer
            if (recordingTimerRef.current) {
                clearInterval(recordingTimerRef.current);
                recordingTimerRef.current = null;
            }
            recordingTimerRef.current = setInterval(() => {
                // Calculate duration derived from start time to avoid drift/stale state
                const duration = Math.floor((Date.now() - recordingStartTimeRef.current) / 1000);

                setState(prev => ({
                    ...prev,
                    recordingDuration: duration
                }));
            }, 1000);

            // Auto-stop after 2 minutes
            if (autoStopTimeoutRef.current) {
                clearTimeout(autoStopTimeoutRef.current);
                autoStopTimeoutRef.current = null;
            }

            autoStopTimeoutRef.current = setTimeout(() => {
                if (mediaRecorderRef.current?.state === 'recording') {
                    stopRecording();
                }
            }, 120000);

        } catch (error) {
            console.error('Failed to start recording:', error);
            setState(prev => ({
                ...prev,
                error: t('interview.error.microphone')
            }));
        }
    };

    const stopRecording = () => {
        if (mediaRecorderRef.current && mediaRecorderRef.current.state === 'recording') {
            mediaRecorderRef.current.stop();

            mediaRecorderRef.current.stream.getTracks().forEach(track => track.stop());

            if (recordingTimerRef.current) {
                clearInterval(recordingTimerRef.current);
                recordingTimerRef.current = null;
            }

            if (autoStopTimeoutRef.current) {
                clearTimeout(autoStopTimeoutRef.current);
                autoStopTimeoutRef.current = null;
            }

            setState(prev => ({
                ...prev,
                isRecording: false
            }));
        }
    };

    const handleRecordingStop = () => {
        const audioBlob = new Blob(audioChunksRef.current, { type: 'audio/webm' });

        // Calculate final duration from ref
        const finalDuration = (Date.now() - recordingStartTimeRef.current) / 1000;
        console.log(`Recording stopped. Duration: ${finalDuration.toFixed(2)}s`);

        if (finalDuration < 1.0) {
            setState(prev => ({
                ...prev,
                error: t('interview.error.too_short')
            }));
            transitionState('ready_to_record');
            return;
        }

        setState(prev => ({
            ...prev,
            audioBlob: audioBlob,
            isRecording: false // Ensure recording state is off
        }));

        // Removed auto-submit to allow review
        // submitAnswer(audioBlob); 
    };

    const submitAnswer = async (blobToSubmit?: Blob) => {
        const audioBlob = blobToSubmit || state.audioBlob;
        if (!audioBlob) return;

        if (!state.sessionId) {
            setState(prev => ({ ...prev, error: t('interview.error.session_not_ready') }));
            transitionState('ready_to_record');
            return;
        }

        if (!state.currentQuestion) {
            setState(prev => ({ ...prev, error: t('interview.error.question_missing') }));
            transitionState('ready_to_record');
            return;
        }

        try {
            transitionState('processing');
            setState(prev => ({ ...prev, isProcessing: true }));

            const formData = new FormData();
            formData.append('session_id', state.sessionId);
            formData.append('question_id', state.currentQuestion.id);
            formData.append('audio', audioBlob, 'answer.webm');

            const startTime = Date.now();
            const res = await apiFetch('/api/interview/submit-answer', {
                method: 'POST',
                body: formData,
            });

            if (!res.ok) {
                const errJson = await res.json().catch(() => null);
                const detail = errJson?.detail;
                const msg =
                    (typeof detail === 'string' && detail) ||
                    (detail?.message as string | undefined) ||
                    (errJson?.message as string | undefined) ||
                    `Request failed (${res.status})`;
                throw new Error(msg);
            }

            const processingTime = (Date.now() - startTime) / 1000;
            console.log(`Answer processed in ${processingTime.toFixed(2)}s`);

            const data = await res.json();

            setState(prev => ({ ...prev, isProcessing: false }));

            if (data.status === 'retry_required') {
                handleRetryRequired(data);
            } else if (data.status === 'success') {
                handleAnswerSuccess(data);
            }

        } catch (error: any) {
            console.error('Failed to submit answer:', error);

            const errorMessage =
                (error instanceof Error ? error.message : '') ||
                'Failed to process answer. Please try again.';

            setState(prev => ({
                ...prev,
                isProcessing: false,
                error: errorMessage
            }));
            transitionState('ready_to_record');
        }
    };

    const handleAnswerSuccess = (data: any) => {
        console.log("handleAnswerSuccess received:", data);

        // Log specific fields to ensure they exist
        console.log("Native Trans:", data.transcription?.native);
        console.log("English Trans:", data.translation?.english);

        setState(prev => ({
            ...prev,
            currentAnswer: {
                native: data.transcription.native,
                english: data.translation.english,
                confidence: data.transcription.confidence
            },
            nextQuestionData: data.next_question,
            isRetryRequired: false,
            isProcessing: false
        }));

        console.log("About to transition to 'reviewing' state");
        console.log("Current state before transition:", currentStateRef.current);
        transitionState('reviewing');
        console.log("transitionState('reviewing') called");

        // Log state after a brief delay to see if it updated
        setTimeout(() => {
            console.log("State after transition attempt:", currentStateRef.current);
        }, 100);
    };

    const handleRetryRequired = (data: any) => {
        setState(prev => ({
            ...prev,
            error: data.message,
            currentAnswer: {
                native: data.transcription || '',
                english: '',
                confidence: data.confidence
            },
            isRetryRequired: true
        }));

        transitionState('ready_to_record');
    };

    const confirmAnswer = () => {
        // Derive flow control from current state snapshot.
        // IMPORTANT: do NOT rely on variables assigned inside setState(updater),
        // because React may defer or double-invoke the updater in dev.
        const nextQuestion = state.nextQuestionData;
        const totalQuestions = state.progress.total;
        const newAnsweredCount = state.progress.answered + 1;
        const allQuestionsAnswered = newAnsweredCount >= totalQuestions;
        const hasNextQuestion = Boolean(nextQuestion);

        console.log("confirmAnswer called:");
        console.log("  - Current progress:", state.progress.current);
        console.log("  - Total questions:", totalQuestions);
        console.log("  - OLD Answered count:", state.progress.answered);
        console.log("  - NEW Answered count:", newAnsweredCount);
        console.log("  - Has next question:", hasNextQuestion);
        console.log("  - All questions answered?", allQuestionsAnswered);

        setState(prev => {
            if (nextQuestion) {
                return {
                    ...prev,
                    currentQuestion: nextQuestion,
                    nextQuestionData: null,
                    currentAnswer: null,
                    audioBlob: null,
                    recordingDuration: 0,
                    error: null,
                    progress: {
                        ...prev.progress,
                        current: prev.progress.current + 1,
                        answered: newAnsweredCount
                    }
                };
            }

            return {
                ...prev,
                currentAnswer: null,
                audioBlob: null,
                recordingDuration: 0,
                error: null,
                progress: {
                    ...prev.progress,
                    answered: newAnsweredCount
                }
            };
        });

        // Backend enforces at least 3 answers.
        // Don't call complete early.
        if (allQuestionsAnswered) {
            console.log(`All ${totalQuestions} questions answered, completing interview...`);
            completeInterview();
            return;
        }

        if (hasNextQuestion) {
            console.log("Moving to next question...");
            transitionState('playing_question');
            return;
        }

        // If the backend didn't provide a next question but we also haven't hit totalQuestions,
        // this is an inconsistent backend state. Avoid calling /complete early.
        console.error("Unexpected state: not all answered but no next question!");
        setState(prev => ({
            ...prev,
            error: t('interview.error.out_of_sync')
        }));
    };

    const retryAnswer = () => {
        setState(prev => ({
            ...prev,
            currentAnswer: null,
            audioBlob: null,
            recordingDuration: 0,
            error: null
        }));

        transitionState('ready_to_record');
    };

    const completeInterview = async () => {
        try {
            // Avoid double-submitting complete
            if (state.isProcessing) return;

            if (!state.sessionId) {
                setState(prev => ({ ...prev, isProcessing: false, error: t('interview.error.session_missing') }));
                return;
            }

            // 1. Mark Interview Complete
            setState(prev => ({
                ...prev,
                isProcessing: true,
                processingMessage: t('interview.finalizing')
            }));

            const formData = new FormData();
            formData.append('session_id', state.sessionId);

            const res = await apiFetch('/api/interview/complete', {
                method: 'POST',
                body: formData,
            });
            if (!res.ok) {
                const errJson = await res.json().catch(() => null);
                const detail = errJson?.detail;
                const msg =
                    (typeof detail === 'string' && detail) ||
                    (detail?.message as string | undefined) ||
                    (errJson?.message as string | undefined) ||
                    `Request failed (${res.status})`;
                throw new Error(msg);
            }

            const data = await res.json();
            console.log('Interview completed:', data);

            // 2. Trigger Listing Generation (The Missing Link)
            if (missionId) {
                setState(prev => ({
                    ...prev,
                    processingMessage: t('interview.generating_listing')
                }));

                try {
                    // Fetch properly formatted interview data from DB
                    const sessionRes = await apiFetch(
                        `/api/mission/${missionId}/interview/latest`
                    );
                    const sessionData = await sessionRes.json();

                    const genRes = await apiFetch(`/api/mission/${missionId}/listing/generate-from-interview`, {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ interview_data: sessionData.interview_data || {} }),
                    });
                    if (!genRes.ok) {
                        if (genRes.status === 503) {
                            throw new Error('Listing generation service is not ready yet. Please wait a moment and retry from Draft page.');
                        }
                        const detail = await genRes.text().catch(() => '');
                        throw new Error(detail || `Generate-from-interview failed (${genRes.status})`);
                    }
                    console.log("Listing generated successfully");
                } catch (genError) {
                    console.error("Listing generation failed (non-fatal):", genError);
                    setState(prev => ({
                        ...prev,
                        error: genError instanceof Error ? genError.message : 'Listing generation failed. Please retry from Draft page.'
                    }));
                    // Continue anyway, we have the interview data
                }
            }

            setState(prev => ({
                ...prev,
                currentState: 'completed',
                isProcessing: false
            }));

            // Sync global state to unlock Draft tab
            if (studioRefetch) {
                // We don't await this to keep UI snappy? 
                // Actually we SHOULD await it to ensure nav guards passes?
                // But StudioLayout doesn't have a guard. DraftListingPage doesn't have a guard.
                // The main issue was missionId being undefined.
                // But refetching ensures the sidebar lock icon disappears immediately.
                await studioRefetch();
            }

            if (missionId) {
                navigate(`/studio/${missionId}/draft`);
            } else {
                navigate('/studio');
            }

        } catch (error: any) {
            console.error('Failed to complete interview:', error);

            const errorMessage =
                (error instanceof Error ? error.message : '') ||
                t('interview.error.complete');

            setState(prev => ({
                ...prev,
                isProcessing: false,
                error: errorMessage
            }));
        }
    };

    // ========================================
    // Effects
    // ========================================

    useEffect(() => {
        const sessionId = searchParams.get('session_id');
        const initKey = `${missionId ?? ''}::${user?.id ?? ''}::${state.language}::${sessionId ?? ''}`;
        if (initInFlightRef.current) return;
        if (lastInitKeyRef.current === initKey) return;

        initInFlightRef.current = true;
        lastInitKeyRef.current = initKey;

        (async () => {
            try {
                if (sessionId) {
                    await resumeInterview(sessionId);
                } else {
                    await initializeInterview(state.language);
                }
            } finally {
                initInFlightRef.current = false;
            }
        })();
    }, [searchParams, missionId, user?.id, state.language]);

    useEffect(() => {
        const handleBeforeUnload = (e: BeforeUnloadEvent) => {
            if (state.progress.answered > 0 && state.currentState !== 'completed') {
                e.preventDefault();
                e.returnValue = t('interview.leave_confirm');
            }
        };

        window.addEventListener('beforeunload', handleBeforeUnload);
        return () => window.removeEventListener('beforeunload', handleBeforeUnload);
    }, [state.progress.answered, state.currentState]);

    // Cleanup audio on unmount
    useEffect(() => {
        return () => {
            if (audioRef.current) {
                audioRef.current.pause();
                audioRef.current = null;
            }

            if (recordingTimerRef.current) {
                clearInterval(recordingTimerRef.current);
                recordingTimerRef.current = null;
            }

            if (autoStopTimeoutRef.current) {
                clearTimeout(autoStopTimeoutRef.current);
                autoStopTimeoutRef.current = null;
            }

            if (mediaRecorderRef.current && mediaRecorderRef.current.state === 'recording') {
                try {
                    mediaRecorderRef.current.stop();
                } catch {
                    // ignore
                }
            }

            if (mediaRecorderRef.current) {
                try {
                    mediaRecorderRef.current.stream.getTracks().forEach(track => track.stop());
                } catch {
                    // ignore
                }
            }
        };
    }, []);

    // ========================================
    // Render
    // ========================================

    return (
        <div className="interview-page min-h-screen bg-gradient-to-br from-orange-50 via-amber-50 to-orange-100 py-8 px-4">
            <ProcessingOverlay
                isVisible={state.isProcessing}
                message={state.processingMessage || t('interview.processing')}
            />

            <div className="max-w-4xl mx-auto">
                {/* Header */}
                <div className="bg-white rounded-2xl shadow-lg p-6 mb-6">
                    <div className="flex items-center justify-between mb-4">
                        <div className="flex-1">
                            <h1 className="text-3xl md:text-4xl font-bold text-gray-900 mb-2">
                                {t('interview.title')}
                            </h1>
                            <p className="text-base md:text-lg text-gray-600">
                                {t('interview.subtitle')}
                            </p>
                        </div>
                    </div>
                </div>

                {/* Progress */}
                <ProgressIndicator
                    current={state.progress.current}
                    total={state.progress.total}
                    answered={state.progress.answered}
                />

                {/* Error Display */}
                {state.error && (
                    <div className="bg-red-50 border-l-4 border-red-500 p-4 mb-6 rounded-xl shadow-md">
                        <div className="flex items-center justify-between">
                            <div className="flex items-center">
                                <AlertTriangle className="w-6 h-6 mr-3 text-red-500" />
                                <p className="text-red-700 font-medium">{state.error}</p>
                            </div>
                            {state.error.includes('audio') && state.currentQuestion && (
                                <button
                                    onClick={() => playQuestionAudio(state.currentQuestion!.audio_url)}
                                    className="ml-4 px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 transition-colors text-sm font-medium"
                                >
                                    {t('interview.retry_audio')}
                                </button>
                            )}
                        </div>
                    </div>
                )}

                {/* Main Content */}
                <div className="bg-white rounded-2xl shadow-xl p-6 md:p-8 border border-orange-100">
                    {state.currentState === 'initializing' && (
                        <div className="text-center py-16">
                            {state.error ? (
                                <div className="text-center">
                                    <AlertTriangle className="w-10 h-10 mx-auto mb-4 text-red-500" />
                                    <p className="text-lg text-red-600 font-medium mb-4">{state.error}</p>
                                    <button
                                        onClick={() => window.location.reload()}
                                        className="px-6 py-2 bg-red-100 text-red-700 rounded-lg hover:bg-red-200 transition-colors font-medium"
                                    >
                                        {t('interview.retry_click')}
                                    </button>
                                </div>
                            ) : (
                                <>
                                    <div className="relative">
                                        <div className="flex justify-center mb-4">
                                            <Palette className="w-10 h-10 text-terracotta" />
                                        </div>
                                        <div className="animate-spin rounded-full h-20 w-20 border-4 border-orange-200 border-t-orange-500 mx-auto mb-6"></div>
                                    </div>
                                    <p className="text-lg text-gray-700 font-medium">{t('interview.preparing')}</p>
                                    <p className="text-sm text-gray-500 mt-2">{t('interview.setting_up_in', { language: state.language === 'kn' ? t('interview.lang_kannada') : t('interview.lang_hindi') })}</p>
                                </>
                            )}
                        </div>
                    )}

                    {(state.currentState === 'playing_question' ||
                        state.currentState === 'ready_to_record' ||
                        state.currentState === 'recording' ||
                        state.currentState === 'reviewing') && (
                            !state.currentQuestion ? (
                                <div className="text-center py-16">
                                    <AlertTriangle className="w-10 h-10 mx-auto mb-4 text-red-500" />
                                    <p className="text-lg text-red-600 font-medium">{t('interview.error.question_missing_short')}</p>
                                    <button
                                        onClick={() => window.location.reload()}
                                        className="mt-4 px-6 py-2 bg-gray-100 rounded-lg hover:bg-gray-200"
                                    >
                                        {t('interview.reload')}
                                    </button>
                                </div>
                            ) : (
                                <>
                                    <QuestionDisplay
                                        questionText={state.currentQuestion.text_native}
                                        questionTextEnglish={state.currentQuestion.text_english}
                                        isPlaying={state.isAudioPlaying}
                                        onReplay={replayQuestionAudio}
                                    />

                                    {/* Persistent Reply Box Area */}
                                    <div className="w-full max-w-3xl mx-auto space-y-6 mt-8 animate-in fade-in slide-in-from-bottom-4 duration-500">
                                        <div className="space-y-4">
                                            {/* Native Language Block */}
                                            <div className="space-y-2">
                                                <label className="block text-sm font-medium text-gray-700">
                                                    <span>
                                                        {state.language === 'en' 
                                                            ? 'Your Answer' 
                                                            : t('interview.reply_label', { language: state.language === 'kn' ? t('interview.lang_kannada') : t('interview.lang_hindi') })}
                                                    </span>
                                                </label>
                                                <div className="relative">
                                                    <textarea
                                                        readOnly
                                                        value={state.currentAnswer?.native || ''}
                                                        className="w-full p-4 rounded-xl border border-gray-200 bg-gray-50 text-gray-800 text-lg resize-none focus:outline-none focus:ring-2 focus:ring-orange-200 transition-all"
                                                        rows={3}
                                                    />
                                                    <div className="absolute top-3 right-3 text-gray-400">
                                                        <FileText className="w-5 h-5" />
                                                    </div>
                                                </div>
                                            </div>

                                            {/* English Translation Block */}
                                            {state.language !== 'en' && (
                                                <div className="space-y-2">
                                                    <label className="block text-sm font-medium text-gray-700 flex justify-between items-center">
                                                        <span>{t('interview.translation_label')}</span>
                                                        {state.currentAnswer && (
                                                            <span className={`text-xs font-semibold px-2 py-1 rounded-full ${state.currentAnswer.confidence >= 0.85 ? 'text-green-600 bg-green-50' : state.currentAnswer.confidence >= 0.7 ? 'text-yellow-600 bg-yellow-50' : 'text-red-600 bg-red-50'}`}>
                                                                {t('interview.confidence', { value: (state.currentAnswer.confidence * 100).toFixed(0) })}
                                                            </span>
                                                        )}
                                                    </label>
                                                    <div className="relative">
                                                        <textarea
                                                            readOnly
                                                            value={state.currentAnswer?.english || ''}
                                                            className="w-full p-4 rounded-xl border border-gray-300 bg-white text-gray-900 text-lg shadow-sm resize-none focus:outline-none focus:ring-2 focus:ring-orange-500 transition-all font-medium"
                                                            rows={3}
                                                        />
                                                        {state.currentAnswer && (
                                                            <div className="absolute top-3 right-3 text-orange-400 text-xl animate-pulse">
                                                                <Sparkles className="w-5 h-5" />
                                                            </div>
                                                        )}
                                                    </div>
                                                </div>
                                            )}
                                        </div>

                                        {/* Action Buttons Area */}
                                        <div className="flex items-center justify-center gap-4 pt-2">
                                            {state.currentState === 'reviewing' ? (
                                                <div className="flex gap-4 w-full">
                                                    <button
                                                        onClick={retryAnswer}
                                                        className="flex-1 py-3 px-4 border border-gray-300 rounded-lg text-gray-700 font-medium hover:bg-gray-50 transition-colors flex items-center justify-center gap-2 group"
                                                    >
                                                        <RotateCcw className="w-4 h-4 group-hover:-rotate-180 transition-transform duration-500" />
                                                        <span>{t('interview.rerecord')}</span>
                                                    </button>

                                                    <button
                                                        onClick={confirmAnswer}
                                                        className="flex-1 py-3 px-4 bg-orange-600 text-white rounded-lg font-medium hover:bg-orange-700 shadow-md transition-colors flex items-center justify-center gap-2 hover:shadow-lg transform active:scale-95"
                                                    >
                                                        <CheckCircle2 className="w-4 h-4" />
                                                        <span>{t('interview.confirm_continue')}</span>
                                                    </button>
                                                </div>
                                            ) : !state.audioBlob ? (
                                                <button
                                                    onClick={state.isRecording ? stopRecording : startRecording}
                                                    className={`
                                                    flex items-center space-x-2 px-6 py-3 rounded-lg font-semibold transition-all relative
                                                    ${state.isRecording
                                                            ? 'bg-red-50 text-red-600 border border-red-200 hover:bg-red-100'
                                                            : 'bg-white text-gray-700 border border-gray-300 hover:bg-gray-50 shadow-sm'
                                                        }
                                                `}
                                                    title={state.isRecording ? t('interview.stop_recording') : t('interview.voice_input')}
                                                >
                                                    {state.isRecording && (
                                                        <span className="absolute -top-1 -right-1 flex h-3 w-3">
                                                            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-400 opacity-75"></span>
                                                            <span className="relative inline-flex rounded-full h-3 w-3 bg-red-500"></span>
                                                        </span>
                                                    )}
                                                    <span>{state.isRecording ? t('interview.stop_recording') : t('interview.voice_input')}</span>
                                                </button>
                                            ) : (
                                                <div className="flex gap-2 items-center animate-in fade-in slide-in-from-bottom-4 w-full justify-center">
                                                    <button
                                                        onClick={() => {
                                                            const audioUrl = URL.createObjectURL(state.audioBlob!);
                                                            new Audio(audioUrl).play();
                                                        }}
                                                        className="flex items-center space-x-2 px-6 py-3 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 text-gray-700 font-medium shadow-sm transition-colors"
                                                    >
                                                        <span>{t('conversation.common.listen')}</span>
                                                    </button>

                                                    <button
                                                        onClick={() => submitAnswer()}
                                                        disabled={state.isProcessing}
                                                        className="flex items-center space-x-2 px-8 py-3 bg-orange-600 text-white rounded-lg hover:bg-orange-700 shadow-md transition-colors font-medium"
                                                    >
                                                        <span>{state.isProcessing ? t('interview.transcribing') : t('interview.transcribe')}</span>
                                                    </button>

                                                    <button
                                                        onClick={() => {
                                                            if (window.confirm(t('interview.discard_confirm'))) {
                                                                setState(prev => ({ ...prev, audioBlob: null }));
                                                            }
                                                        }}
                                                        className="p-3 text-gray-500 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors"
                                                        title={t('interview.discard_recording')}
                                                    >
                                                        <Trash2 className="w-5 h-5" />
                                                    </button>
                                                </div>
                                            )}
                                        </div>
                                    </div>
                                </>
                            )
                        )}

                    {state.currentState === 'completed' && (
                        <div className="text-center py-16">
                            <PartyPopper className="w-16 h-16 mx-auto mb-6 text-terracotta animate-bounce" />
                            <h2 className="text-3xl md:text-4xl font-bold text-gray-900 mb-3">
                                {t('interview.complete')}
                            </h2>
                            <p className="text-lg text-gray-600 mb-4">
                                {t('interview.generating_listing')}
                            </p>
                            <div className="flex justify-center">
                                <div className="animate-spin rounded-full h-8 w-8 border-2 border-green-200 border-t-green-500"></div>
                            </div>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}








