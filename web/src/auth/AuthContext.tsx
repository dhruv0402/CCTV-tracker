import { createContext, useContext, useState, type ReactNode } from "react";
import type { Role } from "../api/client";

interface AuthState {
  token: string | null;
  username: string | null;
  role: Role | null;
  setSession: (token: string, username: string, role: Role) => void;
  logout: () => void;
}

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(null);
  const [username, setUsername] = useState<string | null>(null);
  const [role, setRole] = useState<Role | null>(null);

  const setSession = (t: string, u: string, r: Role) => {
    setToken(t);
    setUsername(u);
    setRole(r);
  };

  const logout = () => {
    setToken(null);
    setUsername(null);
    setRole(null);
  };

  return (
    <AuthContext.Provider value={{ token, username, role, setSession, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
