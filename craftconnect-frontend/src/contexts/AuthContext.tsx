import React, { createContext, useContext, useState, useEffect } from 'react';
import { supabase } from '@/lib/supabase';
import type { Session, User as SupabaseUser } from '@supabase/supabase-js';
import { setAuthToken } from '@/lib/api';

// Extend our app user from Supabase user or just wrap it
interface User {
    id: string;
    phone?: string;
    email?: string;
    name?: string; // from user_metadata
    isAdmin?: boolean;
}

interface AuthContextType {
    user: User | null;
    session: Session | null;
    logout: () => Promise<void>;
    isLoading: boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
    const [user, setUser] = useState<User | null>(null);
    const [session, setSession] = useState<Session | null>(null);
    const [isLoading, setIsLoading] = useState(true);

    useEffect(() => {
        // 1. Get initial session
        supabase.auth.getSession().then(({ data: { session } }) => {
            setSession(session);
            setUser(mapSupabaseUser(session?.user ?? null));
            setAuthToken(session?.access_token ?? null);
            setIsLoading(false);
        });

        // 2. Listen for changes
        const {
            data: { subscription },
        } = supabase.auth.onAuthStateChange((_event, session) => {
            setSession(session);
            setUser(mapSupabaseUser(session?.user ?? null));
            setAuthToken(session?.access_token ?? null);
            setIsLoading(false);
        });

        return () => subscription.unsubscribe();
    }, []);

    const logout = async () => {
        await supabase.auth.signOut();
        setUser(null);
        setSession(null);
        window.location.href = '/login'; // Redirect to login
    };

    return (
        <AuthContext.Provider value={{ user, session, logout, isLoading }}>
            {children}
        </AuthContext.Provider>
    );
}

function mapSupabaseUser(sbUser: SupabaseUser | null): User | null {
    if (!sbUser) return null;
    return {
        id: sbUser.id,
        phone: sbUser.phone,
        email: sbUser.email,
        name: sbUser.user_metadata?.full_name || sbUser.user_metadata?.name || 'Artisan',
        isAdmin: sbUser.user_metadata?.role === 'admin'
    };
}

export function useAuth() {
    const context = useContext(AuthContext);
    if (context === undefined) {
        throw new Error('useAuth must be used within an AuthProvider');
    }
    return context;
}
