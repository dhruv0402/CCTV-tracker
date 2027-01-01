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

type CameraMode = "warehouse" | "biometric_demo";

function Layout({ children, mode }: { children: React.ReactNode; mode: CameraMode }) {
  const { username, role, logout } = useAuth();

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      {mode === "biometric_demo" && (
        <div className="bg-amber-600 px-4 py-1 text-center text-xs font-bold tracking-wider text-slate-950">
          SIMULATED DATA (model_version=mock-0) — NOT FOR PRODUCTION USE
        </div>
      )}
      <nav className="flex items-center justify-between gap-4 border-b border-slate-800 px-6 py-3">
        <div className="flex flex-wrap items-center gap-4">
          <span className="font-semibold text-sky-400">Siona Trace</span>
          {mode === "warehouse" && <span className="text-xs text-emerald-300">No identity matching</span>}
          {(role === "INVESTIGATOR" || role === "APPROVER") &&
            <Link to="/cases" className="text-sm hover:text-sky-300">Cases</Link>}
          {role === "AUDITOR" && <Link to="/audit" className="text-sm hover:text-sky-300">Audit</Link>}
          {mode === "biometric_demo" && role === "OPERATOR" && <>
            <Link to="/review">Review</Link><Link to="/alerts">Alerts</Link><Link to="/layout">Floor plan</Link>
          </>}
          {mode === "biometric_demo" && role === "ENROLMENT_OFFICER" && <Link to="/enrol">Enrol</Link>}
          {mode === "biometric_demo" && role === "ADMIN" && <Link to="/admin">Admin</Link>}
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

function Workspace({ mode }: { mode: CameraMode }) {
  const { token, role } = useAuth();
  return (
    <Layout mode={mode}>
      <ErrorBoundary>
        <Suspense fallback={<PageSkeleton />}>
          <Routes>
            <Route path="/login" element={<LoginPage biometricDemo={mode === "biometric_demo"} />} />
            <Route path="/cases" element={token ? <CasesPage warehouse={mode === "warehouse"} /> : <Navigate to="/login" replace />} />
            <Route path="/audit" element={role === "AUDITOR" ? <AuditPage /> : <Navigate to="/login" replace />} />
            {mode === "biometric_demo" && token && <>
              <Route path="/enrol" element={<EnrolPage />} />
              <Route path="/review" element={<ReviewQueuePage />} />
              <Route path="/alerts" element={<AlertsPage />} />
              <Route path="/layout" element={<LayoutPage />} />
              <Route path="/admin" element={<AdminPage />} />
            </>}
            <Route path="*" element={<Navigate to="/login" replace />} />
          </Routes>
        </Suspense>
      </ErrorBoundary>
    </Layout>
  );
}

export function App() {
  const [mode, setMode] = useState<CameraMode | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    void apiFetch<{ camera_mode: CameraMode }>("/v1/health", { signal: controller.signal })
      .then(({ camera_mode }) => {
        if (camera_mode !== "warehouse" && camera_mode !== "biometric_demo") {
          setFailed(true);
          return;
        }
        setMode(camera_mode);
      })
      .catch(() => { if (!controller.signal.aborted) setFailed(true); });
    return () => controller.abort();
  }, []);
  if (failed) return <p role="alert">Could not verify site mode. Reload or contact your administrator.</p>;
  if (!mode) return <PageSkeleton />;
  return <AuthProvider><BrowserRouter><Workspace mode={mode} /></BrowserRouter></AuthProvider>;
}
