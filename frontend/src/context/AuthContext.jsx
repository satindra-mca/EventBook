import { createContext, useContext, useMemo, useState } from "react";
import { apiRequest, getStoredToken, setStoredToken } from "../api/client";

const AuthContext = createContext(null);

function parseJwtPayload(token) {
  if (!token) return null;
  try {
    const [, payloadB64] = token.split(".");
    const normalized = payloadB64.replace(/-/g, "+").replace(/_/g, "/");
    const json = atob(normalized);
    const payload = JSON.parse(json);
    if (payload.exp && payload.exp * 1000 < Date.now()) {
      return null;
    }
    return {
      id: Number(payload.sub),
      role: payload.role || "USER",
    };
  } catch {
    return null;
  }
}

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => {
    const existing = getStoredToken();
    if (!parseJwtPayload(existing)) {
      setStoredToken(null);
      return null;
    }
    return existing;
  });

  const user = useMemo(() => parseJwtPayload(token), [token]);

  const login = async (email, password) => {
    const data = await apiRequest("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    setStoredToken(data.access_token);
    setToken(data.access_token);
    return parseJwtPayload(data.access_token);
  };

  const register = async (name, email, password) => {
    return apiRequest("/api/auth/register", {
      method: "POST",
      body: JSON.stringify({ name, email, password }),
    });
  };

  const logout = () => {
    setStoredToken(null);
    setToken(null);
  };

  const value = {
    token,
    user,
    isAuthenticated: Boolean(user),
    isAdmin: user?.role === "ADMIN",
    login,
    register,
    logout,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return ctx;
}
