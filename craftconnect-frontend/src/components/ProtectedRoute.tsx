import { Navigate, useLocation } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';

interface ProtectedRouteProps {
    children: React.ReactNode;
    requireAuth?: boolean;
}

/**
 * ProtectedRoute - Guards routes that require authentication.
 * 
 * Usage:
 *   <Route path="/studio" element={<ProtectedRoute><DashboardPage /></ProtectedRoute>} />
 * 
 * If user is not authenticated, redirects to /login with return URL.
 */
export function ProtectedRoute({ children, requireAuth = true }: ProtectedRouteProps) {
    const { user, isLoading } = useAuth();
    const location = useLocation();

    // Show nothing while checking auth state
    if (isLoading) {
        return (
            <div className="flex items-center justify-center min-h-screen">
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
            </div>
        );
    }

    // If auth is required and user is not logged in, redirect to login
    if (requireAuth && !user) {
        // Save the attempted URL for redirecting after login
        return <Navigate to="/login" state={{ from: location }} replace />;
    }

    return <>{children}</>;
}

export default ProtectedRoute;
