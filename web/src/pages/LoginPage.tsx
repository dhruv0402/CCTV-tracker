import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { apiFetch, type Role } from "../api/client";
import { useAuth } from "../auth/AuthContext";

export function LoginPage() {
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
      const payload = JSON.parse(atob(res.access_token.split(".")[1])) as { role: Role };
      setSession(res.access_token, username, payload.role);
      navigate("/review");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
    }
  }

  return (
    <div className="mx-auto mt-20 max-w-md rounded-xl border border-slate-800 bg-slate-900 p-6">
      <h1 className="text-xl font-semibold">Siona Trace — Sign In</h1>
      <p className="mt-1 text-sm text-slate-400">Incident investigation decision-support</p>
      {error && <p className="mt-3 rounded bg-red-950 p-2 text-sm text-red-300">{error}</p>}
      <form onSubmit={handleSubmit} className="mt-4 space-y-4">
        <label className="block text-sm">
          Username
          <input
            className="mt-1 w-full rounded border border-slate-700 bg-slate-950 px-3 py-2"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            required
          />
        </label>
        <label className="block text-sm">
          Password
          <input
            type="password"
            className="mt-1 w-full rounded border border-slate-700 bg-slate-950 px-3 py-2"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </label>
        <label className="block text-sm">
          TOTP Code (optional in dev)
          <input
            className="mt-1 w-full rounded border border-slate-700 bg-slate-950 px-3 py-2"
            value={totp}
            onChange={(e) => setTotp(e.target.value)}
            placeholder="Optional in dev"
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
