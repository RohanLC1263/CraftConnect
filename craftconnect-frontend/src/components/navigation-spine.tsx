import { useLocation, Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';

function NavItem({ to, label, isActive }: { to: string; label: string; isActive: boolean }) {
    return (
        <Link to={to} className="group relative flex items-center justify-center py-4 w-full">
            <span
                className={`
          font-serif tracking-[0.1em] uppercase whitespace-nowrap
          transition-all duration-300
          [writing-mode:vertical-rl] [text-orientation:mixed] rotate-180
          py-2
          text-lg font-bold
          ${isActive
                        ? 'text-terracotta opacity-100 drop-shadow-md border-l-2 border-terracotta'
                        : 'text-stone-400 opacity-80 border-l-2 border-transparent hover:text-white hover:opacity-100'}
        `}
            >
                {label}
            </span>
        </Link >
    );
}

export function NavigationSpine() {
    const location = useLocation();
    const { t } = useTranslation();

    const LOCATIONS = [
        { path: '/studio', label: t('nav.studio') },
        { path: '/collection', label: t('nav.collection') },
        { path: '/conversation', label: t('nav.translator') },
        { path: '/selling-your-work', label: t('nav.tutorial') },
    ];

    const isActive = (path: string) => {
        if (path === '/studio') {
            return location.pathname === '/' ||
                location.pathname.startsWith('/studio') ||
                location.pathname.startsWith('/mission');
        }
        return location.pathname.startsWith(path);
    };

    return (
        <>
            <nav
                className="
          hidden md:flex fixed left-0 top-0 h-screen w-20 
          flex-col items-center justify-center
          bg-[#0F172A] z-50
          border-r border-white/5
          shadow-[4px_0_24px_rgba(0,0,0,0.4)]
          py-6
        "
                aria-label="Gallery Wayfinding"
            >
                <div className="flex flex-col space-y-2">
                    {LOCATIONS.map((loc) => (
                        <NavItem
                            key={loc.path}
                            to={loc.path}
                            label={loc.label}
                            isActive={isActive(loc.path)}
                        />
                    ))}
                </div>
            </nav>

            <nav className="md:hidden fixed top-0 w-full bg-[#0F172A] z-40 border-b border-white/10 text-white">
                <div className="flex items-center justify-between px-6 py-4">
                    <span className="font-serif text-2xl text-white">CraftConnect</span>
                </div>
            </nav>
        </>
    );
}


