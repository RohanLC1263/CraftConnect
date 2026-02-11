// ============================================================================
// FIREBASE CONFIGURATION
// ============================================================================
// To enable Real OTP:
// 1. Go to https://console.firebase.google.com/
// 2. Create a new project (free).
// 3. Enable "Phone Authentication" in Build > Authentication > Sign-in method.
// 4. Go to Project Settings > General > Your apps > web app.
// 5. Copy the "firebaseConfig" object and paste it below.
// ============================================================================

import { initializeApp } from "firebase/app";
import { getAuth } from "firebase/auth";

// REPLACE THIS OBJECT WITH YOUR REAL KEYS
const firebaseConfig = {
    apiKey: "YOUR_API_KEY_HERE",
    authDomain: "YOUR_PROJECT_ID.firebaseapp.com",
    projectId: "YOUR_PROJECT_ID",
    storageBucket: "YOUR_PROJECT_ID.appspot.com",
    messagingSenderId: "YOUR_SENDER_ID",
    appId: "YOUR_APP_ID"
};

// Initialize only if keys are present (basic check)
const isConfigured = firebaseConfig.apiKey !== "YOUR_API_KEY_HERE";

export const app = isConfigured ? initializeApp(firebaseConfig) : null;
export const auth = isConfigured ? getAuth(app!) : null;
export const isFirebaseAuthConfigured = isConfigured;
