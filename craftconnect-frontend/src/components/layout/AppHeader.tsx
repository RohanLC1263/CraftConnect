export function AppHeader() {
    return (
        <header className="h-20 flex items-center justify-between px-8 border-b border-border bg-canvas/95 backdrop-blur-sm sticky top-0 z-10 w-full transition-all duration-200">
            {/* Brand Area */}
            <div className="flex items-center gap-4">
                <h1 className="font-serif text-2xl tracking-tight text-midnight-indigo font-semibold">
                    CraftConnect
                </h1>
                {/* Subtle Divider */}
                <span className="h-4 w-[1px] bg-stone-300 hidden sm:block"></span>
                <span className="text-sm text-stone-500 font-sans tracking-wide hidden sm:block">
                    Artisan Dashboard
                </span>
            </div>

            {/* Right Area: Status / Profile */}
            <div className="flex items-center gap-6">
                {/* Mission Status Placeholder - Will be dynamic later */}
                <div className="hidden md:flex items-center gap-2 px-3 py-1.5 rounded-full bg-mist-grey border border-stone-200">
                    <span className="h-2 w-2 rounded-full bg-turmeric animate-pulse"></span>
                    <span className="text-xs font-medium text-deep-charcoal uppercase tracking-wider">
                        Status: In Progress
                    </span>
                </div>

                {/* User Avatar Placeholder */}
                <div className="h-8 w-8 rounded-full bg-terracotta/10 border border-terracotta/20 flex items-center justify-center text-terracotta font-serif text-sm">
                    A
                </div>
            </div>
        </header>
    );
}
