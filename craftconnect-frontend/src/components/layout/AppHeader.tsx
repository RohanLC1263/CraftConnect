import { useLocation, Link } from "react-router-dom"
import { ChevronRight, LogOut } from "lucide-react"
import { LanguageSwitcher } from "@/components/ui/LanguageSwitcher"
import { useTranslation } from "react-i18next"
import { useAuth } from "@/contexts/AuthContext"

const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i

export function AppHeader() {
    const location = useLocation()
    const { t } = useTranslation()
    const { logout } = useAuth()

    const pathSegments = location.pathname.split('/').filter(Boolean)

    const formatSegment = (segment: string) => {
        if (segment.startsWith('mission_')) return `${t('report.header.mission')} #${segment.slice(8, 12)}...`
        if (UUID_PATTERN.test(segment)) return `${t('report.header.mission')} #${segment.slice(0, 4)}...`

        const translatedSegments: Record<string, string> = {
            studio: t('nav.studio'),
            collection: t('nav.collection'),
            'selling-your-work': t('nav.tutorial'),
            analysis: t('studio.analysis'),
            draft: t('studio.draft'),
            review: t('studio.review'),
            conversation: t('studio.conversation'),
            interview: t('studio.interview'),
            report: t('report.title'),
            mission: t('nav.new_analysis'),
            new: t('nav.new_analysis'),
        }

        return translatedSegments[segment] ?? (segment.charAt(0).toUpperCase() + segment.slice(1).replace('-', ' '))
    }

    const breadcrumbItems = (() => {
        if (location.pathname === '/mission/new') {
            return [{ path: '/mission/new', label: t('nav.new_analysis'), isLast: true }]
        }

        return pathSegments.map((segment, index) => ({
            path: `/${pathSegments.slice(0, index + 1).join('/')}`,
            label: formatSegment(segment),
            isLast: index === pathSegments.length - 1,
        }))
    })()

    return (
        <header className="h-20 flex items-center justify-between px-8 border-b border-border bg-canvas/95 backdrop-blur-sm sticky top-0 z-30 w-full transition-all duration-200">
            <div className="flex items-center gap-4">
                <Link to="/" className="font-serif text-3xl tracking-tight text-midnight-indigo font-semibold hidden md:block hover:opacity-80 transition-opacity">
                    {t('app.title')}
                </Link>

                <span className="h-6 w-[1px] bg-stone-300 hidden md:block"></span>

                <div className="flex items-center text-sm font-sans tracking-wide">
                    <Link to="/studio" className="text-stone-500 hover:text-terracotta transition-colors">
                        {t('nav.dashboard')}
                    </Link>
                    {breadcrumbItems.map((item) => (
                        <div key={item.path} className="flex items-center">
                            <ChevronRight className="w-4 h-4 text-stone-300 mx-1" />
                            {item.isLast ? (
                                <span className="text-deep-charcoal font-medium">{item.label}</span>
                            ) : (
                                <Link to={item.path} className="text-stone-500 hover:text-terracotta transition-colors">
                                    {item.label}
                                </Link>
                            )}
                        </div>
                    ))}
                </div>
            </div>

            <div className="flex items-center gap-4">
                <LanguageSwitcher />

                <span className="h-6 w-[1px] bg-stone-300"></span>

                <button
                    onClick={logout}
                    className="flex items-center gap-2 px-4 py-2 text-sm font-medium text-stone-600 hover:text-terracotta transition-colors rounded-lg hover:bg-stone-100"
                    title={t('nav.logout')}
                >
                    <LogOut className="w-4 h-4" />
                    <span className="hidden md:inline">{t('nav.logout')}</span>
                </button>
            </div>
        </header>
    )
}



