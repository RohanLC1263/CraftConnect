"use client"

import { createContext, useContext, useEffect, useCallback, useRef, useState, useMemo } from 'react';
import type { ReactNode } from 'react';
import { useParams } from 'react-router-dom';

import { apiFetch, toAssetUrl } from '@/lib/api';
import type { ReadinessData } from '@/types/curators-seal';

// ============================================================================
// TYPES - Derived from mission_report.json schema
// ============================================================================

interface AuditTrail {
    execution_start_time: string;
    execution_end_time: string;
    steps_completed: string[];
    errors_encountered: string[];
    agent_versions: Record<string, string>;
}

interface QualityReport {
    quality_score: number;
    lighting_quality: string;
    sharpness?: number;
    color_accuracy?: number;
    composition?: { framing?: string; background?: string };
    issues: string[];
    recommendations: string[];
}

interface TrustProfile {
    craft_identity: string;
    confidence: string;
    region: string;
    sub_region?: string;
    technique: string;
    materials: string[];
    estimated_creation_time?: string;
    cultural_significance: string;
    profile_sections?: Array<{ id: string; content?: string | null }>;
}

type MaybeContent = string | { content?: string | null } | null | undefined;

interface ListingDraft {
    title?: MaybeContent;
    short_description?: MaybeContent;
    description?: MaybeContent; // Matches backend
    full_description?: MaybeContent; // Frontend legacy
    bullet_points?: Array<MaybeContent>;
    features?: Array<MaybeContent>;
    suggested_category?: string;
    tags?: string[];
    suggested_price_range?: { min: number; max: number; currency: string };
    size_estimate?: string;
}

interface MarketplaceReport {
    quality_report?: QualityReport;
    trust_profile?: TrustProfile;
    listing_draft?: ListingDraft;
    readiness_report?: ReadinessData | Record<string, unknown>;
}

interface MissionReport {
    mission_id: string;
    image_id: string;
    status: 'SUCCESS' | 'PARTIAL' | 'FAILED' | 'IN_PROGRESS' | 'PENDING' | 'CURATED_CATALOG' | 'WORKING_DRAFT' | 'COMPLETED';
    created_at: string;
    image?: string;
    predicted_class: string;
    confidence_score: number;
    decision_type: string;
    rag_retrieval_uri?: string;
    retrieval_quality_summary?: { no_matches: boolean; avg_similarity: number };
    story_text?: string;
    citations?: Array<{ source: string; reference?: string }>;
    story_confidence_level?: string;
    story_generation_status?: string;
    interview_status?: 'NOT_STARTED' | 'IN_PROGRESS' | 'COMPLETED'; // From backend wrapper
    marketplace_report?: MarketplaceReport;
    llm_backend_used?: string;
    fallbacks_triggered: boolean;
    audit_trail: AuditTrail;
}

// ============================================================================
// NAVIGATION STATE TYPES
// ============================================================================

type NavState = 'complete' | 'active' | 'attention' | 'default' | 'locked';

interface NavigationStates {
    analysis: NavState;
    draft: NavState;
    story: NavState;
    review: NavState;
}

// ============================================================================
// USER EDITS - Stored locally, not in mission_report
// ============================================================================

interface ArtisanInfo {
    name: string;
    yearsOfExperience: string;
    certifications: string;
}

interface UserEdits {
    listingDraft: Partial<ListingDraft>;
    artisanInfo: ArtisanInfo;
}

// ============================================================================
// CONTEXT VALUE TYPE
// ============================================================================

interface StudioContextValue {
    // Core data
    missionId: string | undefined;
    missionReport: MissionReport | null;
    interviewStatus: string; // New field
    loading: boolean;
    error: string | null;

    // Derived data (for convenience)
    imageUrl: string | null;
    qualityReport: QualityReport | null;
    trustProfile: TrustProfile | null;
    listingDraft: ListingDraft | null;
    readinessReport: ReadinessData | null;

    // User edits
    userEdits: UserEdits;
    updateListingDraft: (updates: Partial<ListingDraft>) => void;
    updateArtisanInfo: (updates: Partial<ArtisanInfo>) => void;

    // Navigation state
    navStates: NavigationStates;
    activePage: string;
    setActivePage: (page: string) => void;

    // Actions
    refetch: () => Promise<void>;
    sealMission: () => Promise<void>;
}

// ============================================================================
// CONTEXT CREATION
// ============================================================================

const StudioContext = createContext<StudioContextValue | undefined>(undefined);

function normalizeReadinessReport(raw: MarketplaceReport['readiness_report']): ReadinessData | null {
    if (!raw) return null;

    const candidate = raw as Partial<ReadinessData> & {
        overall_score?: number;
        blocking_issues?: string[];
        checklist?: unknown;
    };

    // New schema: checklist is an array of items
    if (candidate.readiness_level && Array.isArray(candidate.checklist)) {
        return candidate as ReadinessData;
    }

    // Legacy schema: checklist is a record of booleans + blocking_issues
    if (candidate.readiness_level && candidate.checklist && typeof candidate.checklist === 'object' && !Array.isArray(candidate.checklist)) {
        const checklistRecord = candidate.checklist as Record<string, boolean>;
        const blockingIssues = Array.isArray(candidate.blocking_issues) ? candidate.blocking_issues : [];
        const isBlocking = (key: string) => blockingIssues.some((s) => s.toLowerCase().includes(key.replace(/_/g, ' ')));

        const buildItem = (id: string, displayName: string): ReadinessData['checklist'][number] => {
            const passed = Boolean(checklistRecord[id]);
            return {
                id,
                item: id,
                display_name: displayName,
                status: passed ? 'complete' : 'needs_input',
                severity: passed ? 'advisory' : (isBlocking(id) ? 'blocking' : 'advisory'),
                rationale: '',
                why_it_matters: '',
                impact_type: '',
                how_to_fix: passed ? '' : `Complete: ${displayName}`,
                applicable_marketplaces: [],
                non_ai_field: false,
            };
        };

        const checklist: ReadinessData['checklist'] = [
            buildItem('image_quality', 'Image Quality'),
            buildItem('craft_identity', 'Craft Identity Verified'),
            buildItem('listing_content', 'Listing Content Complete'),
            buildItem('artisan_info', 'Artisan Information'),
        ];

        const overallScore = typeof candidate.overall_score === 'number'
            ? candidate.overall_score
            : Math.round((checklist.filter((i) => i.status === 'complete').length / checklist.length) * 100);

        return {
            eligibility_summary: { status: 'unknown', reasoning: blockingIssues },
            readiness_level: candidate.readiness_level,
            readiness_description: '',
            checklist,
            suggested_next_steps: [],
            positive_signals: [],
            assumptions_and_limits: [],
            agent_version: 'legacy-normalized',
            metadata_mapping: { overall_score: overallScore },
        };
    }

    return null;
}

// ============================================================================
// NAVIGATION STATE DERIVATION (Backend-driven)
// ============================================================================

function deriveNavigationStates(
    report: MissionReport | null,
    userEdits: UserEdits,
    activePage: string,
    interviewStatus: string
): NavigationStates {
    if (!report) {
        return {
            analysis: activePage === 'analysis' ? 'active' : 'default',
            draft: 'default',
            story: 'default',
            review: 'default',
        };
    }

    const mp = report.marketplace_report;
    const listing = mp?.listing_draft;
    const isInterviewComplete = interviewStatus === 'COMPLETED';

    const hasContent = (value: unknown): boolean => {
        if (!value) return false;
        if (typeof value === 'string') return value.trim().length > 0;
        if (typeof value === 'object' && value !== null && 'content' in value) {
            const c = (value as { content?: unknown }).content;
            return typeof c === 'string' && c.trim().length > 0;
        }
        return false;
    };

    // Visual Analysis state (Always open)
    let analysisState: NavState = 'default';
    if (report.status === 'SUCCESS' || report.status === 'COMPLETED') analysisState = 'complete';
    else if (report.status === 'PARTIAL' || report.status === 'FAILED') analysisState = 'attention';

    // Draft Listing state (always accessible)
    let draftState: NavState = 'default';
    if (hasContent(listing?.title) && (hasContent(listing?.description) || hasContent(listing?.full_description))) {
        draftState = 'complete';
    } else if (report.story_generation_status !== 'SUCCESS') {
        draftState = 'attention';
    }

    // Story state (Deprecated? Or mapped to Interview?) - Assuming Interview IS the story step in new flow?
    // User requested "Visual Analysis -> Interview -> Draft Listing -> Review"
    // So 'story' nav item might be irrelevant or renamed? 
    // StudioNavigation has 'interview'. The code here handles 'story'.
    // I will lock 'story' if interview is not complete, same as draft.
    let storyState: NavState = 'default';
    if (!isInterviewComplete) storyState = 'locked';
    else {
        const hasArtisanInfo = userEdits.artisanInfo.name.trim().length > 0;
        if (hasArtisanInfo) storyState = 'complete';
        else storyState = 'attention';
    }

    return {
        analysis: activePage === 'analysis' ? 'active' : analysisState,
        draft: activePage === 'draft' ? 'active' : draftState,
        story: activePage === 'story' ? 'active' : storyState,
        review: activePage === 'review' ? 'active' : 'default',
    };
}

// ============================================================================
// PROVIDER COMPONENT
// ============================================================================

interface StudioProviderProps {
    children: ReactNode;
}

export function StudioProvider({ children }: StudioProviderProps) {
    const { missionId } = useParams<{ missionId: string }>();
    const [missionReport, setMissionReport] = useState<MissionReport | null>(null);
    const [interviewStatus, setInterviewStatus] = useState<string>('NOT_STARTED'); // New state
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [activePage, setActivePage] = useState('analysis');
    const [inputImageUrl, setInputImageUrl] = useState<string | null>(null); // Store from status API

    const hasLoadedOnceRef = useRef(false);
    const abortRef = useRef<AbortController | null>(null);

    // User edits (persisted locally, not sent to backend until save)
    const [userEdits, setUserEdits] = useState<UserEdits>({
        listingDraft: {},
        artisanInfo: { name: '', yearsOfExperience: '', certifications: '' },
    });

    // Fetch mission report
    const fetchMissionReport = useCallback(async () => {
        const isUuidLike = (value: string): boolean => {
            // Accept canonical UUIDs; keep it strict to avoid backend 22P02 errors.
            return /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(value);
        };

        if (!missionId) {
            abortRef.current?.abort();
            abortRef.current = null;
            setMissionReport(null);
            setInterviewStatus('NOT_STARTED');
            setError(null);
            setLoading(false);
            setInputImageUrl(null);
            hasLoadedOnceRef.current = false;
            return;
        }

        if (!isUuidLike(missionId)) {
            abortRef.current?.abort();
            abortRef.current = null;
            setMissionReport(null);
            setError('Invalid mission id. Please return to Studio and open a mission.');
            setLoading(false);
            setInputImageUrl(null);
            hasLoadedOnceRef.current = false;
            return;
        }

        abortRef.current?.abort();
        const controller = new AbortController();
        abortRef.current = controller;

        if (!hasLoadedOnceRef.current) {
            setLoading(true);
        }
        setError(null);

        try {
            const response = await apiFetch(`/api/mission/${missionId}/status`, { signal: controller.signal });
            if (!response.ok) throw new Error('Failed to fetch mission status');

            const statusData = await response.json();

            if (statusData.interview_status) {
                setInterviewStatus(statusData.interview_status);
            }

            // Store input_image_url from status response
            if (statusData.input_image_url) {
                setInputImageUrl(statusData.input_image_url);
            }

            const currentStatus = statusData.global_status ?? statusData.status ?? 'IN_PROGRESS';

            // If mission is complete, use result_json from status response
            if (['SUCCESS', 'PARTIAL', 'FAILED', 'CURATED_CATALOG', 'WORKING_DRAFT', 'COMPLETED'].includes(currentStatus)) {
                if (statusData.result_json) {
                    // Use result_json directly from status response
                    setMissionReport(statusData.result_json);
                } else {
                    // Construct minimal report from status
                    setMissionReport({
                        mission_id: missionId,
                        image_id: missionId,
                        status: currentStatus,
                        created_at: new Date().toISOString(),
                        predicted_class: 'UNKNOWN',
                        confidence_score: 0,
                        decision_type: 'PENDING',
                        fallbacks_triggered: false,
                        audit_trail: {
                            execution_start_time: '',
                            execution_end_time: '',
                            steps_completed: [],
                            errors_encountered: [],
                            agent_versions: {},
                        },
                    });
                }
            } else {
                // Mission still in progress
                setMissionReport({
                    mission_id: missionId,
                    image_id: missionId,
                    status: currentStatus,
                    created_at: new Date().toISOString(),
                    predicted_class: 'ANALYZING...',
                    confidence_score: 0,
                    decision_type: 'PENDING',
                    fallbacks_triggered: false,
                    audit_trail: {
                        execution_start_time: '',
                        execution_end_time: '',
                        steps_completed: [],
                        errors_encountered: [],
                        agent_versions: {},
                    },
                });
            }

            hasLoadedOnceRef.current = true;
        } catch (err) {
            if (abortRef.current?.signal.aborted) {
                return;
            }
            // Don't log AbortError from cleanup - it's just React StrictMode unmounting
            if (err instanceof Error && err.name === 'AbortError') {
                return;
            }
            console.error('Error fetching mission:', err);
            // Only set error for actual failures, not for in-progress missions
            // In-progress missions will show loading state instead
            const errorMessage = err instanceof Error ? err.message : 'Unknown error';
            if (!errorMessage.includes('IN_PROGRESS') && !errorMessage.includes('PENDING')) {
                setError(errorMessage);
            }
            hasLoadedOnceRef.current = true;
        } finally {
            if (!abortRef.current?.signal.aborted) {
                setLoading(false);
            }
        }
    }, [missionId]);

    useEffect(() => {
        fetchMissionReport();
    }, [missionId]);

    useEffect(() => {
        return () => {
            abortRef.current?.abort();
        };
    }, []);

    // Polling for in-progress missions
    useEffect(() => {
        if (!missionReport || !['IN_PROGRESS', 'PENDING', 'PROCESSING'].includes(missionReport.status)) return;

        let timeoutId: number | undefined;
        const tick = async () => {
            if (document.visibilityState === 'hidden') {
                timeoutId = window.setTimeout(tick, 5000);
                return;
            }
            await fetchMissionReport();
            timeoutId = window.setTimeout(tick, 5000);
        };

        timeoutId = window.setTimeout(tick, 5000);

        return () => {
            if (timeoutId) window.clearTimeout(timeoutId);
        };
    }, [missionReport?.status]);

    // Update functions for user edits
    const updateListingDraft = useCallback((updates: Partial<ListingDraft>) => {
        setUserEdits(prev => ({
            ...prev,
            listingDraft: { ...prev.listingDraft, ...updates },
        }));
    }, []);

    const updateArtisanInfo = useCallback((updates: Partial<ArtisanInfo>) => {
        setUserEdits(prev => ({
            ...prev,
            artisanInfo: { ...prev.artisanInfo, ...updates },
        }));
    }, []);

    // Seal mission action
    const sealMission = useCallback(async () => {
        if (!missionId) return;

        try {
            const response = await apiFetch(`/api/mission/${missionId}/seal`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    userEdits,
                }),
            });
            await response.json().catch(() => null);

            try {
                await fetchMissionReport();
            } catch (refreshErr) {
                console.warn('Mission sealed, but refresh failed:', refreshErr);
            }
        } catch (err) {
            console.error('Error sealing mission:', err);
            throw err;
        }
    }, [missionId, userEdits, fetchMissionReport]);

    // Derive navigation states
    const navStates = deriveNavigationStates(missionReport, userEdits, activePage, interviewStatus);

    // Derived convenience values
    const mp = missionReport?.marketplace_report;

    // Map backend TrustProfile (with sections) to frontend TrustProfile (flat)
    let trustProfile = mp?.trust_profile || null;
    if (trustProfile && trustProfile.profile_sections) {
        const regionSection = trustProfile.profile_sections.find((s) => s.id === 'craft_region');
        const techniqueSection = trustProfile.profile_sections.find((s) => s.id === 'craft_technique');

        trustProfile = {
            ...trustProfile,
            region: regionSection?.content || trustProfile.region || '',
            technique: techniqueSection?.content || trustProfile.technique || ''
        };
    }

    const imageUrl = useMemo(() => {
        // Priority 1: Use local image path deterministically (instantly served by FastAPI /data static mount)
        if (missionId) {
            return toAssetUrl(`/data/missions/${missionId}/ingest/input_image.jpg`);
        }
        // Priority 2: Fallback to the cloud storage link from the DB
        if (inputImageUrl) {
            return inputImageUrl;
        }
        // Fallback: null (no image available)
        return null;
    }, [inputImageUrl, missionId]);

    const value: StudioContextValue = {
        missionId,
        missionReport,
        interviewStatus,
        loading,
        error,
        imageUrl,
        qualityReport: mp?.quality_report || null,
        trustProfile,
        listingDraft: mp?.listing_draft || null,
        readinessReport: normalizeReadinessReport(mp?.readiness_report),
        userEdits,
        updateListingDraft,
        updateArtisanInfo,
        navStates,
        activePage,
        setActivePage,
        refetch: fetchMissionReport,
        sealMission,
    };

    return <StudioContext.Provider value={value}>{children}</StudioContext.Provider>;
}

// ============================================================================
// HOOK
// ============================================================================

export function useStudio() {
    const context = useContext(StudioContext);
    if (!context) {
        throw new Error('useStudio must be used within a StudioProvider');
    }
    return context;
}

export type { MissionReport, QualityReport, TrustProfile, ListingDraft, ReadinessData, NavState, NavigationStates, ArtisanInfo };
