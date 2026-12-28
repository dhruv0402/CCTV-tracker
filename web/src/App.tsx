import { lazy, Suspense, useEffect, useState } from "react";
import { BrowserRouter, Link, Navigate, Route, Routes } from "react-router-dom";
import { apiFetch } from "./api/client";
import { AuthProvider, useAuth } from "./auth/AuthContext";
import { ErrorBoundary } from "./components/ErrorBoundary";

const AdminPage = lazy(() => import("./pages/AdminPage").then((m) => ({ default: m.AdminPage })));
const AlertsPage = lazy(() => import("./pages/AlertsPage").then((m) => ({ default: m.AlertsPage })));
const AuditPage = lazy(() => import("./pages/AuditPage").then((m) => ({ default: m.AuditPage })));
const CasesPage = lazy(() => import("./pages/CasesPage").then((m) => ({ default: m.CasesPage })));
const EnrolPage = lazy(() => import("./pages/EnrolPage").then((m) => ({ default: m.EnrolPage })));
const LayoutPage = lazy(() => import("./pages/LayoutPage").then((m) => ({ default: m.LayoutPage })));
const LoginPage = lazy(() => import("./pages/LoginPage").then((m) => ({ default: m.LoginPage })));
const ReviewQueuePage = lazy(() =>
  import("./pages/ReviewQueuePage").then((m) => ({ default: m.ReviewQueuePage }))
);

function PageSkeleton() {
  return (
    <div className="space-y-4 animate-pulse" aria-label="Loading page">
      <div className="h-7 w-64 rounded bg-slate-800" />
      <div className="h-48 w-full rounded-xl bg-slate-900" />
    </div>
  );
}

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
          <ErrorBoundary>
            <Suspense fallback={<PageSkeleton />}>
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
            </Suspense>
          </ErrorBoundary>
        </Layout>
      </BrowserRouter>
    </AuthProvider>
  );
}
