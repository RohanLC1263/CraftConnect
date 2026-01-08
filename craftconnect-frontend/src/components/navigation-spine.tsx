"use client"

import { useLocation, Link } from 'react-router-dom';

const LOCATIONS = [
    { path: '/studio', label: 'Studio' },
    { path: '/collection', label: 'Private Collection' },
    { path: '/selling-your-work', label: 'Selling Your Work' },
];

function NavItem({ to, label, isActive }: { to: string; label: string; isActive: boolean }) {
    return (
        <Link to={to} className="group relative flex items-center justify-center py-4">
            {/* Active Indicator (Dot) - Positioned spatially relative to text */}
            <div
                className={`
          absolute -left-3 w-1.5 h-1.5 rounded-full transition-all duration-ritual
          ${isActive ? 'bg-deep-charcoal opacity-100' : 'bg-stone-400 opacity-0 group-hover:opacity-50'}
        `}
            />

            {/* Label - Rotated Vertical */}
            <span
                className={`
          font-sans text-xs tracking-widest uppercase whitespace-nowrap
          transition-colors duration-ritual
          [writing-mode:vertical-rl] [text-orientation:mixed] rotate-180
          ${isActive ? 'text-deep-charcoal font-medium' : 'text-stone-400 font-normal hover:text-stone-600'}
        `}
            >
                {label}
            </span>
        </Link>
    );
}

export function NavigationSpine() {
    const location = useLocation();

    // Simple active check (startswith for nested routes vs exact)
    const isActive = (path: string) => {
        if (path === '/studio') return location.pathname.startsWith('/studio') || location.pathname === '/';
        return location.pathname.startsWith(path);
    };

    return (
        <>
            {/* Desktop Vertical Spine */}
            <nav
                className="
          hidden md:flex fixed left-0 top-0 h-screen w-16 
          flex-col items-center justify-center 
          bg-transparent z-40
          mix-blend-multiply
        "
                aria-label="Gallery Wayfinding"
            >
                <div className="flex flex-col space-y-12">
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

            {/* Mobile Header Fallback */}
            <nav className="md:hidden fixed top-0 w-full bg-white/90 backdrop-blur-sm z-40 border-b border-stone-100">
                <div className="flex items-center justify-between px-6 py-4">
                    <span className="font-serif text-lg text-midnight-indigo">CraftConnect</span>
                    {/* Simple Locations Text Trigger - In a real app this would toggle a modal */}
                    <span className="font-sans text-xs uppercase tracking-widest text-stone-500">Locations</span>
                </div>
            </nav>
        </>
    );
}
