import type { ReactNode } from "react";
import { NavigationSpine } from "@/components/navigation-spine";
import { AppHeader } from "./AppHeader";
import { Toaster } from "@/components/ui/toaster";

interface AppLayoutProps {
    children: ReactNode;
}

export function AppLayout({ children }: AppLayoutProps) {
    return (
        <div className="flex h-screen w-full bg-canvas text-foreground font-sans overflow-hidden">
            {/* Museum Navigation Spine */}
            <NavigationSpine />

            {/* Main Content Area - Offset for Spine */}
            <div className="flex-1 flex flex-col h-full overflow-hidden relative md:pl-20">
                <AppHeader />

                {/* Scrollable Page Content */}
                <main className="flex-1 overflow-y-auto scroll-smooth">
                    <div className="container max-w-7xl mx-auto">
                        {children}
                    </div>
                </main>
            </div>

            <Toaster />
        </div>
    );
}
