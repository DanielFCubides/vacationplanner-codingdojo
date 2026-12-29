import { BACKEND_URL } from '../config/constants.js';

const KEYCLOAK_URL = import.meta.env.VITE_KEYCLOAK_URL || 'https://keycloack.dfcubidesc.com';
const REALM = import.meta.env.VITE_KEYCLOAK_REALM || 'habit-tracker';
const CLIENT_ID = import.meta.env.VITE_KEYCLOAK_CLIENT_ID || 'auth-service';
// Keycloak returns to the auth service, which exchanges the code and sets the session cookie.
const REDIRECT_URI = import.meta.env.VITE_KEYCLOAK_REDIRECT_URI || 'http://localhost:8000/auth/login';
const SCOPES = import.meta.env.VITE_KEYCLOAK_SCOPES || 'openid profile email';

// The Keycloak page that signs the user in. The auth service requires a state.
const getLoginUrl = () => {
    const params = new URLSearchParams({
        client_id: CLIENT_ID,
        response_type: 'code',
        redirect_uri: REDIRECT_URI,
        scope: SCOPES,
        state: btoa(Math.random().toString()).slice(10, 30),
    });
    return `${KEYCLOAK_URL}/realms/${REALM}/protocol/openid-connect/auth?${params}`;
};

// The logged-in user, or null when there is no usable session.
const checkSession = async () => {
    try {
        const response = await fetch(`${BACKEND_URL}/auth/silent_check`, {
            credentials: 'include',
            headers: { 'Accept': 'application/json' },
        });
        if (!response.ok) {
            if (response.status !== 401 && response.status !== 403) {
                console.warn(`Session check returned ${response.status}`);
            }
            return null;
        }
        const data = await response.json();
        return data.userinfo || data;
    } catch (error) {
        console.error('Session check failed:', error);
        return null;
    }
};

const logout = async () => {
    try {
        await fetch(`${BACKEND_URL}/auth/logout`, {
            method: 'POST',
            credentials: 'include',
            headers: { 'Accept': 'application/json' },
        });
    } catch (error) {
        console.warn('Backend logout request failed:', error);
    }
};

export default { getLoginUrl, checkSession, logout };
