"use client"

import { useNavigate, useLocation } from 'react-router-dom';
import { useStudio } from '@/contexts/StudioContext';
import { useTranslation } from 'react-i18next';
import { Eye, PenTool, Stamp, MessageSquare } from 'lucide-react';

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
        label: t('studio.interview'),
        path: 'interview',
        icon: MessageSquare,
        description: t('studio.interview.title'),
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
];

export function StudioNavigation() {
    const navigate = useNavigate();
    const location = useLocation();
    const { missionId, setActivePage, loading, navStates } = useStudio();
    const { t } = useTranslation();

    const navItems = getNavItems(t);
    const currentPath = location.pathname.split('/').pop() || 'analysis';

    const handleNavigate = (path: string) => {
        if (!missionId) return;
        setActivePage(path);
        navigate(`/studio/${missionId}/${path}`);
    };

    return (
        <nav className="fixed top-20 left-0 md:left-20 right-0 bg-terracotta border-b border-white/10 z-20 shadow-md transition-all duration-200">
            <div className="w-full px-6 flex items-center justify-between">
                <div className="flex items-center">
                    {navItems.map((item) => {
                        const navState = (navStates as any)[item.id] || 'default';
                        const isLocked = navState === 'locked';
                        const isActive = currentPath === item.path;

                        return (
                            <button
                                key={item.id}
                                onClick={() => !isLocked && handleNavigate(item.path)}
                                disabled={loading || isLocked}
                                className={`
                                    relative flex items-center gap-3 px-6 py-4
                                    transition-all duration-200 border-r border-white/10
                                    ${isActive
                                        ? 'text-white bg-white/10'
                                        : isLocked
                                            ? 'text-white/30 cursor-not-allowed bg-terracotta-darker'
                                            : 'text-white/70 hover:text-white hover:bg-white/5 cursor-pointer'
                                    }
                                    ${loading ? 'opacity-50' : ''}
                                `}
                                aria-current={isActive ? 'page' : undefined}
                                title={isLocked ? t('studio.nav.unlock_hint') : ''}
                            >
                                <div className="flex items-center gap-2">
                                    <item.icon className={`w-5 h-5 ${isLocked ? 'opacity-50' : ''}`} />
                                    <span className="text-sm font-medium hidden md:inline tracking-wide">
                                        {item.label}
                                    </span>
                                    {isLocked && <span className="ml-1 text-xs opacity-50">Locked</span>}
                                </div>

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
