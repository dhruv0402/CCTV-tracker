import { useEffect, useState } from "react";
import { BrowserRouter, Link, Navigate, Route, Routes } from "react-router-dom";
import { apiFetch } from "./api/client";
import { AuthProvider, useAuth } from "./auth/AuthContext";
import { AdminPage } from "./pages/AdminPage";
import { AlertsPage } from "./pages/AlertsPage";
import { AuditPage } from "./pages/AuditPage";
import { CasesPage } from "./pages/CasesPage";
import { EnrolPage } from "./pages/EnrolPage";
import { LayoutPage } from "./pages/LayoutPage";
import { LoginPage } from "./pages/LoginPage";
import { ReviewQueuePage } from "./pages/ReviewQueuePage";

function Layout({ children }: { children: React.ReactNode }) {
  const { username, role, logout } = useAuth();
  const [simulated, setSimulated] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");

  useEffect(() => {
    void apiFetch<{ simulated_data?: boolean }>("/v1/health")
      .then((h) => setSimulated(Boolean(h.simulated_data)))
      .catch(() => setSimulated(false));
  }, []);

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      {simulated && (
        <div className="bg-amber-600 px-4 py-1 text-center text-xs font-bold tracking-wider text-slate-950">
          SIMULATED DATA (model_version=mock-0) — NOT FOR PRODUCTION USE
        </div>
      )}
      <nav className="flex items-center justify-between gap-4 border-b border-slate-800 px-6 py-3">
        <div className="flex items-center gap-6">
          <span className="font-semibold text-sky-400">Siona Trace</span>
          <Link to="/review" className="text-sm hover:text-sky-300">Review</Link>
          <Link to="/alerts" className="text-sm hover:text-sky-300">Alerts</Link>
          <Link to="/layout" className="text-sm hover:text-sky-300">Floor Plan</Link>
          <Link to="/enrol" className="text-sm hover:text-sky-300">Enrol</Link>
          <Link to="/cases" className="text-sm hover:text-sky-300">Cases</Link>
          <Link to="/audit" className="text-sm hover:text-sky-300">Audit</Link>
          <Link to="/admin" className="text-sm hover:text-sky-300">Admin</Link>
        </div>
        <div className="mx-4 flex-1 max-w-xl">
          <input
            type="search"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search cases, cameras, zones, alerts..."
            aria-label="Search Siona Trace"
            className="w-full rounded-xl border border-white/15 bg-white/5 px-4 py-2 text-sm text-slate-100 placeholder-slate-400 shadow-inner backdrop-blur-md transition focus:border-sky-400/50 focus:bg-white/10 focus:outline-none focus:ring-2 focus:ring-sky-400/20"
          />
        </div>
        <div className="flex items-center gap-3 text-sm">
          {username ? (
            <>
              <span className="text-slate-400">{username} ({role})</span>
              <button onClick={logout} className="rounded border border-slate-700 px-2 py-1 text-xs">
                Logout
              </button>
            </>
          ) : (
            <Link to="/login" className="text-sky-400">Sign In</Link>
          )}
        </div>
      </nav>
      <main className="mx-auto max-w-6xl p-6">{children}</main>
    </div>
  );
}

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Layout>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/enrol" element={<EnrolPage />} />
            <Route path="/review" element={<ReviewQueuePage />} />
            <Route path="/alerts" element={<AlertsPage />} />
            <Route path="/layout" element={<LayoutPage />} />
            <Route path="/cases" element={<CasesPage />} />
            <Route path="/audit" element={<AuditPage />} />
            <Route path="/admin" element={<AdminPage />} />
            <Route path="*" element={<Navigate to="/login" replace />} />
          </Routes>
        </Layout>
      </BrowserRouter>
    </AuthProvider>
  );
}
