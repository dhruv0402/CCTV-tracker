import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { apiFetch, type Role } from "../api/client";
import { useAuth } from "../auth/AuthContext";

export function LoginPage({ biometricDemo = false }: { biometricDemo?: boolean }) {
  const { setSession } = useAuth();
  const navigate = useNavigate();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [totp, setTotp] = useState("");
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      const res = await apiFetch<{ access_token: string }>("/v1/auth/login", {
        method: "POST",
        body: JSON.stringify({ username, password, totp }),
      });
      const session = await apiFetch<{ username: string; role: Role; site_scope: string[] }>(
        "/v1/auth/me", {}, res.access_token
      );
      setSession(res.access_token, session.username, session.role, session.site_scope);
      setPassword("");
      setTotp("");
      const demoHomes: Partial<Record<Role, string>> = {
        OPERATOR: "/review", ENROLMENT_OFFICER: "/enrol", ADMIN: "/admin",
      };
      const home = session.role === "AUDITOR" ? "/audit" : "/cases";
      navigate(biometricDemo ? demoHomes[session.role] ?? home : home);

    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
    }
  }

  return (
    <div className="mx-auto mt-20 max-w-md rounded-xl border border-slate-800 bg-slate-900 p-6">
      <h1 className="text-xl font-semibold">Siona Trace — Sign In</h1>
      <p className="mt-1 text-sm text-slate-400">Incident investigation decision-support</p>
      {error && <p role="alert" className="mt-3 rounded bg-red-950 p-2 text-sm text-red-300">{error}</p>}
      <form onSubmit={handleSubmit} className="mt-4 space-y-4">
        <label className="block text-sm">
          Username
          <input
            className="mt-1 w-full rounded border border-slate-700 bg-slate-950 px-3 py-2"
            autoComplete="username"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            required
          />
        </label>
        <label className="block text-sm">
          Password
          <input
            type="password"
            autoComplete="current-password"
            className="mt-1 w-full rounded border border-slate-700 bg-slate-950 px-3 py-2"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </label>
        <label className="block text-sm">
          Authenticator code
          <input
            className="mt-1 w-full rounded border border-slate-700 bg-slate-950 px-3 py-2"
            autoComplete="one-time-code"
            inputMode="numeric"
            value={totp}
            onChange={(e) => setTotp(e.target.value)}
            placeholder="Required outside local development"
          />
        </label>
        <button
          type="submit"
          className="w-full rounded bg-sky-600 py-2 font-medium text-white hover:bg-sky-500"
        >
          Sign In
        </button>
      </form>
    </div>
  );
}
