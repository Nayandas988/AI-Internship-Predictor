
import {
    useCallback,
    useEffect,
    useState,
} from "react";

import { apiRequest } from "../lib/api";
import { AuthContext } from "./auth-context";

const TOKEN_KEY = "internship_predictor_access_token";

export function AuthProvider({ children }) {
    const [user, setUser] = useState(null);
    const [token, setToken] = useState(
        () => localStorage.getItem(TOKEN_KEY)
    );
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        let active = true;

        async function restoreSession() {
            if (!token) {
                setLoading(false);
                return;
            }

            try {
                const currentUser = await apiRequest("/auth/me", {
                    token,
                });

                if (active) {
                    setUser(currentUser);
                }
            } catch (error) {
                if (active && error.status === 401) {
                    localStorage.removeItem(TOKEN_KEY);
                    setToken(null);
                    setUser(null);
                }
            } finally {
                if (active) {
                    setLoading(false);
                }
            }
        }

        restoreSession();

        return () => {
            active = false;
        };
    }, [token]);

    const register = useCallback(async (email, password) => {
        return apiRequest("/auth/register", {
            method: "POST",
            body: { email, password },
        });
    }, []);

    const login = useCallback(async (email, password) => {
        const response = await apiRequest("/auth/login", {
            method: "POST",
            body: { email, password },
        });

        localStorage.setItem(TOKEN_KEY, response.access_token);
        setToken(response.access_token);

        try {
            const currentUser = await apiRequest("/auth/me", {
                token: response.access_token,
            });

            setUser(currentUser);
            return currentUser;
        } catch (error) {
            localStorage.removeItem(TOKEN_KEY);
            setToken(null);
            setUser(null);
            throw error;
        }
    }, []);

    const logout = useCallback(() => {
        localStorage.removeItem(TOKEN_KEY);
        setToken(null);
        setUser(null);
    }, []);

    const value = {
        user,
        token,
        loading,
        isAuthenticated: Boolean(user && token),
        register,
        login,
        logout,
    };

    return (
        <AuthContext.Provider value={value}>
            {children}
        </AuthContext.Provider>
    );
}
