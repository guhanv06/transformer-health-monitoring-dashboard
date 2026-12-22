import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api } from "../services/api";
import { TokenResponse, User } from "../types";

interface AuthContextValue {
  user: User | null;
  token: string | null;
  isLoading: boolean;
  login: (username: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  isAdmin: boolean;
  canOperate: boolean;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(() => localStorage.getItem("thm_access_token"));
  const [isLoading, setIsLoading] = useState<boolean>(true);

  useEffect(() => {
    let active = true;
    const hydrate = async () => {
      if (!token) {
        if (active) setIsLoading(false);
        return;
      }
      try {
        const me = await api.get<User>("/api/v1/auth/me");
        if (active) setUser(me);
      } catch {
        localStorage.removeItem("thm_access_token");
        if (active) {
          setToken(null);
          setUser(null);
        }
      } finally {
        if (active) setIsLoading(false);
      }
    };
    hydrate();
    return () => {
      active = false;
    };
  }, [token]);

  const login = useCallback(async (username: string, password: string) => {
    const res = await api.post<TokenResponse>("/api/v1/auth/login", { username, password });
    localStorage.setItem("thm_access_token", res.access_token);
    setToken(res.access_token);
    setUser(res.user);
  }, []);

  const logout = useCallback(async () => {
    try {
      await api.post("/api/v1/auth/logout");
    } catch {
      // Best-effort server audit log
    }
    localStorage.removeItem("thm_access_token");
    setToken(null);
    setUser(null);
  }, []);

  const value: AuthContextValue = {
    user,
    token,
    isLoading,
    login,
    logout,
    isAdmin: user?.role === "ADMIN",
    canOperate: user?.role === "ADMIN" || user?.role === "ENGINEER",
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used within AuthProvider");
  }
  return ctx;
}
