import { createContext, useContext, useState, type ReactNode } from "react";
import type { Role } from "../api/client";

interface AuthState {
  token: string | null;
  username: string | null;
  role: Role | null;
  siteScope: string[];
  setSession: (token: string, username: string, role: Role, sites: string[]) => void;
  logout: () => void;
}

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(null);
  const [username, setUsername] = useState<string | null>(null);
  const [role, setRole] = useState<Role | null>(null);

  const [siteScope, setSiteScope] = useState<string[]>([]);

  const setSession = (t: string, u: string, r: Role, sites: string[]) => {
    setToken(t);
    setUsername(u);
    setRole(r);
    setSiteScope(sites);
  };

  const logout = () => {
    setToken(null);
    setUsername(null);
    setRole(null);
    setSiteScope([]);
  };

  return (
    <AuthContext.Provider value={{ token, username, role, siteScope, setSession, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
