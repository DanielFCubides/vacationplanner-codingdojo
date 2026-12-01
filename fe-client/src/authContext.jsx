import React, { createContext, useState, useEffect } from 'react';
import authService from "./services/authService.js";

const AuthContext = createContext();

const AuthProvider = ({ children }) => {
    const [user, setUser] = useState(null);
    const [loading, setLoading] = useState(true);

    // Neither authService call rejects: both handle their own errors.
    useEffect(() => {
        authService.checkSession().then((currentUser) => {
            setUser(currentUser);
            setLoading(false);
        });
    }, []);

    const logout = async () => {
        setLoading(true);
        await authService.logout();
        setUser(null);
        setLoading(false);
    };

    const value = {
        user,
        loading,
        logout,
        isAuthenticated: !!user
    };

    return (
        <AuthContext.Provider value={value}>
            {children}
        </AuthContext.Provider>
    );
};

export { AuthContext, AuthProvider };
