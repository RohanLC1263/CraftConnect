import { useLocation, Link } from "react-router-dom"
import { ChevronRight, LogOut } from "lucide-react"
import { LanguageSwitcher } from "@/components/ui/LanguageSwitcher"
import { useTranslation } from "react-i18next"
import { useAuth } from "@/contexts/AuthContext"



export function AppHeader() {
    const location = useLocation()
    const { t } = useTranslation()
    const { logout } = useAuth()


    const pathSegments = location.pathname.split('/').filter(Boolean)

    // Helper to format segment label
    const formatSegment = (segment: string) => {
        if (segment.startsWith('mission_')) return `Mission #${segment.slice(8, 12)}...`
        return segment.charAt(0).toUpperCase() + segment.slice(1).replace('-', ' ')
    }




    return (
        <header className="h-20 flex items-center justify-between px-8 border-b border-border bg-canvas/95 backdrop-blur-sm sticky top-0 z-30 w-full transition-all duration-200">
            {/* Brand Area / Breadcrumbs */}
            <div className="flex items-center gap-4">
                <Link to="/" className="font-serif text-3xl tracking-tight text-midnight-indigo font-semibold hidden md:block hover:opacity-80 transition-opacity">
                    {t('app.title')}
                </Link>

                {/* Divider */}
                <span className="h-6 w-[1px] bg-stone-300 hidden md:block"></span>

                {/* Breadcrumbs */}
                <div className="flex items-center text-sm font-sans tracking-wide">
                    <Link to="/studio" className="text-stone-500 hover:text-terracotta transition-colors">
                        {t('nav.dashboard')}
                    </Link>
                    {pathSegments.map((segment, index) => {
                        const path = `/${pathSegments.slice(0, index + 1).join('/')}`
                        const isLast = index === pathSegments.length - 1

                        return (
                            <div key={path} className="flex items-center">
                                <ChevronRight className="w-4 h-4 text-stone-300 mx-1" />
                                {isLast ? (
                                    <span className="text-deep-charcoal font-medium">{formatSegment(segment)}</span>
                                ) : (
                                    <Link to={path} className="text-stone-500 hover:text-terracotta transition-colors">
                                        {formatSegment(segment)}
                                    </Link>
                                )}
                            </div>
                        )
                    })}
                </div>
            </div>

            {/* Right Area: Language Switcher & Logout */}
            <div className="flex items-center gap-4">
                <LanguageSwitcher />

                {/* Divider */}
                <span className="h-6 w-[1px] bg-stone-300"></span>

                {/* Logout Button */}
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
    );
}
