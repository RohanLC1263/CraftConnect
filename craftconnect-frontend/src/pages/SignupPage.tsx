"use client"

import { useEffect } from 'react';
import { useNavigate } from 'react-router-dom';

/**
 * SignupPage
 * 
 * Simplified to redirect to the unified Auth page (LoginPage)
 * with ?mode=signup to ensure a single source of truth for auth logic.
 */
export default function SignupPage() {
    const navigate = useNavigate();

    useEffect(() => {
        // Redirect to login page with signup mode
        navigate('/login?mode=signup', { replace: true });
    }, [navigate]);

    return (
        <div className="min-h-screen bg-[#0F172A] flex items-center justify-center text-white">
            <p>Redirecting to Sign Up...</p>
        </div>
    );
}
