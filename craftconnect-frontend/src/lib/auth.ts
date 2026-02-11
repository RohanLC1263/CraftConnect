import { auth, isFirebaseAuthConfigured as firebaseConfigured } from './firebase';
import { RecaptchaVerifier, signInWithPhoneNumber, type ConfirmationResult } from 'firebase/auth';

export const isFirebaseAuthConfigured = firebaseConfigured;

// ============================================================================
// AUTH NOTIFICATION SERVICE
// ============================================================================

export interface AuthResult {
    success: boolean;
    data?: any;
    error?: string;
    mode: 'demo' | 'real';
}

// Global variable to store confirmation result during the flow
let confirmationResult: ConfirmationResult | null = null;

// Setup Recaptcha (Required for Real Firebase Phone Auth)
export const setupRecaptcha = (buttonId: string) => {
    if (!isFirebaseAuthConfigured || !auth) return null;

    try {
        // @ts-ignore
        if (!window.recaptchaVerifier) {
            // @ts-ignore
            window.recaptchaVerifier = new RecaptchaVerifier(auth, buttonId, {
                'size': 'invisible',
                'callback': () => {
                    // reCAPTCHA solved
                    console.log('Recaptcha solved');
                }
            });
        }
        // @ts-ignore
        return window.recaptchaVerifier;
    } catch (error) {
        console.error("Recaptcha setup error:", error);
        return null;
    }
};

/**
 * Send OTP (Handles both Demo and Real modes)
 */
export const sendOTP = async (phoneNumber: string): Promise<AuthResult> => {
    // 1. DEMO MODE
    if (!isFirebaseAuthConfigured || !auth) {
        console.log(`[Demo Auth] Sending OTP to ${phoneNumber}...`);
        // Simulate network delay
        await new Promise(resolve => setTimeout(resolve, 1500));
        return { success: true, mode: 'demo' };
    }

    // 2. REAL MODE (Firebase)
    try {
        const formattedPhone = phoneNumber.startsWith('+') ? phoneNumber : `+91${phoneNumber}`;
        // @ts-ignore
        const appVerifier = window.recaptchaVerifier;
        if (!appVerifier) throw new Error("Recaptcha not verified");

        confirmationResult = await signInWithPhoneNumber(auth, formattedPhone, appVerifier);
        return { success: true, mode: 'real', data: confirmationResult };

    } catch (error: any) {
        console.error("Real Auth Error:", error);
        return { success: false, mode: 'real', error: error.message };
    }
};

/**
 * Verify OTP (Handles both Demo and Real modes)
 * P0-6: Demo mode now requires explicit 4-digit OTP validation
 */
export const verifyOTP = async (otp: string): Promise<AuthResult> => {
    // 1. DEMO MODE - P0-6: Stricter validation
    if (!isFirebaseAuthConfigured) {
        console.warn('[AUTH] Running in DEMO mode - Firebase not configured. SET UP FIREBASE FOR PRODUCTION.');
        await new Promise(resolve => setTimeout(resolve, 1500));

        // Require valid 4-6 digit OTP format
        if (!/^\d{4,6}$/.test(otp)) {
            return { success: false, mode: 'demo', error: 'OTP must be 4-6 digits' };
        }

        return { success: true, mode: 'demo' };
    }

    // 2. REAL MODE
    try {
        if (!confirmationResult) throw new Error("No verification session found");
        const result = await confirmationResult.confirm(otp);
        return { success: true, mode: 'real', data: result.user };
    } catch (error: any) {
        console.error("Real Verify Error:", error);
        return { success: false, mode: 'real', error: error.message };
    }
};
