"use client"

import { useNavigate, useLocation } from 'react-router-dom';
import { useStudio } from '@/contexts/StudioContext';
import { useTranslation } from 'react-i18next';
import { Eye, PenTool, Stamp, MessageSquare } from 'lucide-react';

// ============================================================================
// FEATURE FLAGS
// ============================================================================
const FEATURE_FLAGS = {
    CONVERSATION_ASSISTANT: import.meta.env.VITE_FEATURE_CONVERSATION === 'true'
};

// ============================================================================
// NAVIGATION ITEMS CONFIGURATION (with i18n keys)
// ============================================================================

const getNavItems = (t: (key: string) => string) => [
    {
        id: 'analysis',
        label: t('studio.analysis'),
        path: 'analysis',
        icon: Eye,
        description: t('studio.analysis.title'),
    },
    {
        id: 'interview',
        label: 'Interview',
        path: 'interview',
        icon: MessageSquare,
        description: 'Customize with Voice',
    },
    {
        id: 'draft',
        label: t('studio.draft'),
        path: 'draft',
        icon: PenTool,
        description: t('studio.draft.title'),
    },
    {
        id: 'review',
        label: t('studio.review'),
        path: 'review',
        icon: Stamp,
        description: t('studio.review.title'),
    },
    // Gated behind feature flag
    ...(FEATURE_FLAGS.CONVERSATION_ASSISTANT ? [{
        id: 'conversation',
        label: t('studio.conversation'),
        path: 'conversation',
        icon: MessageSquare,
        description: t('conversation.title'),
    }] : []),
];


// ============================================================================
// STATE INDICATOR COMPONENT
// ============================================================================



// ============================================================================
// MAIN NAVIGATION COMPONENT
// ============================================================================

export function StudioNavigation() {
    const navigate = useNavigate();
    const location = useLocation();
    const { missionId, setActivePage, loading } = useStudio();
    const { t } = useTranslation();

    // Get nav items with translations
    const navItems = getNavItems(t);

    // Derive active page from URL
    const currentPath = location.pathname.split('/').pop() || 'analysis';

    const handleNavigate = (path: string) => {
        if (!missionId) return;
        setActivePage(path);
        navigate(`/studio/${missionId}/${path}`);
    };

    return (
        <nav className="fixed top-20 left-0 md:left-20 right-0 bg-terracotta border-b border-white/10 z-20 shadow-md transition-all duration-200">
            <div className="w-full px-6 flex items-center justify-between">
                {/* Navigation Tabs */}
                <div className="flex items-center">
                    {navItems.map((item) => {
                        const isActive = currentPath === item.path;




                        return (
                            <button
                                key={item.id}
                                onClick={() => handleNavigate(item.path)}
                                disabled={loading}
                                className={`
                                    relative flex items-center gap-3 px-6 py-4
                                    transition-all duration-200 border-r border-white/10
                                    ${isActive
                                        ? 'text-white bg-white/10'
                                        : 'text-white/70 hover:text-white hover:bg-white/5'
                                    }
                                    ${loading ? 'opacity-50 cursor-not-allowed' : 'cursor-pointer'}
                                `}
                                aria-current={isActive ? 'page' : undefined}
                            >


                                {/* Icon & Label */}
                                <div className="flex items-center gap-2">
                                    <span className={`text-sm font-medium hidden md:inline tracking-wide`}>
                                        {item.label}
                                    </span>
                                </div>

                                {/* Active Indicator Line */}
                                {isActive && (
                                    <span className="absolute bottom-0 left-0 right-0 h-0.5 bg-white shadow-[0_-2px_6px_rgba(255,255,255,0.4)]" />
                                )}
                            </button>
                        );
                    })}
                </div>
            </div>
        </nav>
    );
}
