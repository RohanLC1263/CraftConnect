"use client"

import { useState, useEffect } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { Mail, Lock, User, ArrowRight, Loader2, AlertCircle, CheckCircle2 } from 'lucide-react';
import { supabase } from '@/lib/supabase';
import { useAuth } from '@/contexts/AuthContext';

type AuthMode = 'login' | 'signup';

export default function LoginPage() {
    const navigate = useNavigate();
    const [searchParams] = useSearchParams();
    const { user } = useAuth();

    // Auth State
    const [authMode, setAuthMode] = useState<AuthMode>('login');
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState('');
    const [success, setSuccess] = useState('');

    // Fields
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    // Signup only
    const [fullName, setFullName] = useState('');
    const [phone, setPhone] = useState('');

    // Redirect if already logged in (cleanup)
    useEffect(() => {
        if (user) navigate('/studio');
    }, [user, navigate]);

    // Handle URL mode (?mode=signup)
    useEffect(() => {
        if (searchParams.get('mode') === 'signup') setAuthMode('signup');
    }, [searchParams]);

    const cleanError = () => { setError(''); setSuccess(''); };
    useEffect(() => cleanError, [authMode]);

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setLoading(true);
        cleanError();

        try {
            if (authMode === 'login') {
                const { error } = await supabase.auth.signInWithPassword({
                    email,
                    password
                });
                if (error) throw error;
                // Success: AuthContext handles redirect
            } else {
                if (!fullName) throw new Error("Full Name is required");

                const { error, data } = await supabase.auth.signUp({
                    email,
                    password,
                    options: {
                        data: {
                            full_name: fullName,
                            phone: phone || undefined
                        }
                    }
                });
                if (error) throw error;

                if (data.session) {
                    navigate('/studio');
                } else {
                    setSuccess("Account created! Checks your email if confirmation is enabled, or try logging in.");
                }
            }
        } catch (err: any) {
            setError(err.message || "Authentication failed");
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="min-h-screen bg-[#0F172A] flex items-center justify-center p-4">
            <div className="w-full max-w-md">

                {/* Header Logo */}
                <div className="text-center mb-8">
                    <Link to="/" className="font-serif text-3xl font-bold text-white tracking-wide">
                        CraftConnect
                    </Link>
                    <p className="text-white/40 text-sm mt-2">
                        {authMode === 'login' ? 'Welcome back to your studio' : 'Join the artisan community'}
                    </p>
                </div>

                <div className="bg-white/5 border border-white/10 rounded-2xl p-8 shadow-2xl backdrop-blur-sm">

                    {/* Mode Toggles */}
                    <div className="flex gap-4 mb-8 border-b border-white/10 pb-1">
                        <button
                            onClick={() => setAuthMode('login')}
                            className={`pb-3 text-sm font-medium transition-all ${authMode === 'login'
                                    ? 'text-[#E07A5F] border-b-2 border-[#E07A5F]'
                                    : 'text-white/40 hover:text-white'
                                }`}
                        >
                            Login
                        </button>
                        <button
                            onClick={() => setAuthMode('signup')}
                            className={`pb-3 text-sm font-medium transition-all ${authMode === 'signup'
                                    ? 'text-[#E07A5F] border-b-2 border-[#E07A5F]'
                                    : 'text-white/40 hover:text-white'
                                }`}
                        >
                            Sign Up
                        </button>
                    </div>

                    {/* Feedback Messages */}
                    {error && (
                        <div className="mb-6 p-4 bg-red-500/10 border border-red-500/20 rounded-lg flex gap-3 text-red-400 text-sm animate-in fade-in">
                            <AlertCircle className="w-5 h-5 shrink-0" />
                            <p>{error}</p>
                        </div>
                    )}
                    {success && (
                        <div className="mb-6 p-4 bg-emerald-500/10 border border-emerald-500/20 rounded-lg flex gap-3 text-emerald-400 text-sm animate-in fade-in">
                            <CheckCircle2 className="w-5 h-5 shrink-0" />
                            <p>{success}</p>
                        </div>
                    )}

                    <form onSubmit={handleSubmit} className="space-y-5">

                        {/* Signup Extra Fields */}
                        {authMode === 'signup' && (
                            <div className="space-y-4 animate-in fade-in slide-in-from-top-2">
                                <div>
                                    <label className="block text-xs uppercase tracking-wider text-white/50 mb-1.5 font-medium">Full Name</label>
                                    <div className="relative">
                                        <User className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-white/40" />
                                        <input
                                            type="text"
                                            required
                                            value={fullName}
                                            onChange={e => setFullName(e.target.value)}
                                            className="w-full bg-black/20 border border-white/10 rounded-lg py-3 pl-10 pr-4 text-white focus:border-[#E07A5F] focus:ring-1 focus:ring-[#E07A5F] outline-none transition-all placeholder:text-white/10"
                                            placeholder="John Doe"
                                        />
                                    </div>
                                </div>
                                <div>
                                    <label className="block text-xs uppercase tracking-wider text-white/50 mb-1.5 font-medium">Phone (Optional)</label>
                                    <input
                                        type="tel"
                                        value={phone}
                                        onChange={e => setPhone(e.target.value)}
                                        className="w-full bg-black/20 border border-white/10 rounded-lg py-3 px-4 text-white focus:border-[#E07A5F] focus:ring-1 focus:ring-[#E07A5F] outline-none transition-all placeholder:text-white/10"
                                        placeholder="+91..."
                                    />
                                </div>
                            </div>
                        )}

                        {/* Standard Fields */}
                        <div>
                            <label className="block text-xs uppercase tracking-wider text-white/50 mb-1.5 font-medium">Email</label>
                            <div className="relative">
                                <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-white/40" />
                                <input
                                    type="email"
                                    required
                                    value={email}
                                    onChange={e => setEmail(e.target.value)}
                                    className="w-full bg-black/20 border border-white/10 rounded-lg py-3 pl-10 pr-4 text-white focus:border-[#E07A5F] focus:ring-1 focus:ring-[#E07A5F] outline-none transition-all placeholder:text-white/10"
                                    placeholder="you@company.com"
                                />
                            </div>
                        </div>

                        <div>
                            <label className="block text-xs uppercase tracking-wider text-white/50 mb-1.5 font-medium">Password</label>
                            <div className="relative">
                                <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-white/40" />
                                <input
                                    type="password"
                                    required
                                    minLength={6}
                                    value={password}
                                    onChange={e => setPassword(e.target.value)}
                                    className="w-full bg-black/20 border border-white/10 rounded-lg py-3 pl-10 pr-4 text-white focus:border-[#E07A5F] focus:ring-1 focus:ring-[#E07A5F] outline-none transition-all placeholder:text-white/10"
                                    placeholder="••••••••"
                                />
                            </div>
                        </div>

                        <button
                            type="submit"
                            disabled={loading}
                            className="w-full bg-[#E07A5F] hover:bg-[#E07A5F]/90 disabled:opacity-50 text-white font-bold py-3.5 rounded-lg shadow-lg active:scale-[0.98] transition-all flex items-center justify-center gap-2 mt-2"
                        >
                            {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : (
                                <>
                                    {authMode === 'login' ? 'Login' : 'Create Account'}
                                    <ArrowRight className="w-5 h-5 opacity-80" />
                                </>
                            )}
                        </button>
                    </form>
                </div>

                {authMode === 'login' && (
                    <p className="text-center mt-6 text-sm text-white/40">
                        Forgot your password? <a href="#" className="text-[#E07A5F] hover:underline">Reset it</a>
                    </p>
                )}
            </div>
        </div>
    );
}
