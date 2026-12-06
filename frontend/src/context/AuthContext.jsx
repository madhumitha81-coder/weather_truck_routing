import React, { createContext, useContext, useState, useEffect, useCallback } from "react";
import { fetchUserInfo } from "../services/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [accessToken, setAccessToken] = useState(null);
  const [refreshToken, setRefreshToken] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadStoredAuth = useCallback(async () => {
    try {
      const storedAccess = localStorage.getItem("access_token");
      const storedRefresh = localStorage.getItem("refresh_token");
      if (storedAccess && storedRefresh) {
        setAccessToken(storedAccess);
        setRefreshToken(storedRefresh);
        const userData = await fetchUserInfo(storedAccess);
        setUser(userData);
      }
    } catch (err) {
      localStorage.removeItem("access_token");
      localStorage.removeItem("refresh_token");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadStoredAuth();
  }, [loadStoredAuth]);

  const login = useCallback(async (googleCredential) => {
    setError("");
    try {
      const API_BASE = (
        import.meta.env.VITE_API_BASE_URL ||
        (import.meta.env.DEV
          ? "http://127.0.0.1:8000"
          : "https://weather-truck-routing-seven.vercel.app")
      ).replace(/\/$/, "");

      const response = await fetch(`${API_BASE}/api/auth/social/google/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id_token: googleCredential }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || data.detail || "Google login failed");
      }

      const { access, refresh, user: userData } = data;
      setAccessToken(access);
      setRefreshToken(refresh);
      setUser(userData);
      localStorage.setItem("access_token", access);
      localStorage.setItem("refresh_token", refresh);
      return userData;
    } catch (err) {
      setError(err.message);
      throw err;
    }
  }, []);

  const logout = useCallback(async () => {
    try {
      const API_BASE = (
        import.meta.env.VITE_API_BASE_URL ||
        (import.meta.env.DEV
          ? "http://127.0.0.1:8000"
          : "https://weather-truck-routing-seven.vercel.app")
      ).replace(/\/$/, "");

      await fetch(`${API_BASE}/api/auth/logout/`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${accessToken}`,
        },
      });
    } catch {
    } finally {
      setUser(null);
      setAccessToken(null);
      setRefreshToken(null);
      localStorage.removeItem("access_token");
      localStorage.removeItem("refresh_token");
    }
  }, [accessToken]);

  const refreshAccessToken = useCallback(async () => {
    try {
      const API_BASE = (
        import.meta.env.VITE_API_BASE_URL ||
        (import.meta.env.DEV
          ? "http://127.0.0.1:8000"
          : "https://weather-truck-routing-seven.vercel.app")
      ).replace(/\/$/, "");

      const response = await fetch(`${API_BASE}/api/auth/token/refresh/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh: refreshToken }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error("Token refresh failed");
      }

      setAccessToken(data.access);
      localStorage.setItem("access_token", data.access);
      return data.access;
    } catch {
      await logout();
      throw new Error("Session expired");
    }
  }, [refreshToken, logout]);

  const value = {
    user,
    accessToken,
    isAuthenticated: !!user,
    loading,
    error,
    login,
    logout,
    refreshAccessToken,
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}