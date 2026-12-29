import Dashboard from "./Dashboard.jsx";
import LandingPage from "./LandingPage.jsx";
import TripDetailsView from "./tripDetailsView.tsx";
import NewTripWizard from "./components/NewTripWizard.tsx";
import { AuthProvider } from "./authContext.jsx";
import React from 'react';
import { useAuth } from "./hooks/useAuth.js";
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';

// Shown while the session is being checked
const LoadingScreen = ({ message }) => {
    return (
        <div className="min-h-screen bg-gray-50 flex items-center justify-center">
            <div className="text-center">
                <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-green-600 mx-auto mb-4"></div>
                <p className="text-gray-600">{message}</p>
            </div>
        </div>
    );
};

// Protected Route Component
const ProtectedRoute = ({ children }) => {
    const { isAuthenticated, loading } = useAuth();

    if (loading) return <LoadingScreen message="Loading..." />;

    return isAuthenticated ? children : <Navigate to="/" replace />;
};

const RootHandler = () => {
    const { isAuthenticated, loading } = useAuth();

    if (loading) return <LoadingScreen message="Processing authentication..." />;
    if (isAuthenticated) return <Navigate to="/dashboard" replace />;
    return <LandingPage />;
};

const App = () => {
    return (
        <Routes>
            {/* Landing Page — redirects to /dashboard if session cookie is active */}
            <Route path="/" element={<RootHandler />} />

            {/* Protected Dashboard Route */}
            <Route
                path="/dashboard"
                element={
                    <ProtectedRoute>
                        <Dashboard />
                    </ProtectedRoute>
                }
            />

            {/* New Trip Wizard - Protected */}
            <Route
                path="/trips/new"
                element={
                    <ProtectedRoute>
                        <NewTripWizard />
                    </ProtectedRoute>
                }
            />

            {/* Trip Details - Protected */}
            <Route
                path="/trips/:tripId"
                element={
                    <ProtectedRoute>
                        <TripDetailsView />
                    </ProtectedRoute>
                }
            />

            {/* Catch all - redirect to landing page */}
            <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
    );
};

// Root component with providers
const AppWithProviders = () => {
    return (
        <Router>
            <AuthProvider>
                <App />
            </AuthProvider>
        </Router>
    );
};

export default AppWithProviders;
