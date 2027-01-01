import { useEffect, useState, type FormEvent } from "react";
import { apiFetch } from "../api/client";
import { useAuth } from "../auth/AuthContext";

interface CaseItem {
  case_id: string;
  site_id: string;
  reason: string;
  status: string;
  window_start: string;
  window_end: string;
}

interface CameraEvent {
  event_id: string;
  camera_id: string;
  zone_id: string;
  ts_start: string;
  ts_end: string;
  event_type: "MOTION" | "RECORDER_MARKER" | "PACKAGE_CANDIDATE";
}

function localTime(milliseconds: number) {
  const date = new Date(milliseconds);
  return new Date(milliseconds - date.getTimezoneOffset() * 60_000).toISOString().slice(0, 16);
}

const eventLabels: Record<CameraEvent["event_type"], string> = {
  MOTION: "Motion event",
  RECORDER_MARKER: "Recorder marker",
  PACKAGE_CANDIDATE: "Possible package movement",
};

const inputClass = "mt-1 w-full rounded border border-slate-700 bg-slate-950 px-3 py-2";
const buttonClass = "rounded border border-sky-700 px-3 py-2 text-sm hover:bg-sky-900 disabled:opacity-50";

export function CasesPage({ warehouse = true }: { warehouse?: boolean }) {
  const { token, role, siteScope } = useAuth();
  const [site, setSite] = useState(siteScope[0] ?? "");
  const [reason, setReason] = useState("");
  const [zone, setZone] = useState(warehouse ? "loading-bay" : "z-stores");
  const [start, setStart] = useState(() => localTime(Date.now() - 3600_000));
  const [end, setEnd] = useState(() => localTime(Date.now() + 60_000));
  const [cases, setCases] = useState<CaseItem[]>([]);
  const [timeline, setTimeline] = useState<{ id: string; items: CameraEvent[] } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const mayView = role === "INVESTIGATOR" || role === "APPROVER";

  useEffect(() => {
    if (!token || !mayView) return;
    const controller = new AbortController();
    void apiFetch<{ items: CaseItem[] }>("/v1/cases", { signal: controller.signal }, token)
      .then(({ items }) => setCases(items))
      .catch((err: Error) => { if (!controller.signal.aborted) setError(err.message); });
    return () => controller.abort();
  }, [token, mayView]);

  async function run(action: () => Promise<void>) {
    if (busy) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    try { await action(); }
    catch (err) { setError(err instanceof Error ? err.message : "Could not complete the request."); }
    finally { setBusy(false); }
  }

  async function refresh() {
    const res = await apiFetch<{ items: CaseItem[] }>("/v1/cases", {}, token);
    setCases(res.items);
  }

  function create(e: FormEvent) {
    e.preventDefault();
    void run(async () => {
      await apiFetch("/v1/cases", {
        method: "POST",
        body: JSON.stringify({
          site_id: site,
          reason,
          window_start: new Date(start).toISOString(),
          window_end: new Date(end).toISOString(),
          scope_zone_ids: [zone],
        }),
      }, token);
      setNotice("Case opened.");
      setReason("");
      await refresh();
    });
  }

  function transition(caseId: string, decision?: "APPROVE" | "REJECT") {
    void run(async () => {
      await apiFetch(`/v1/cases/${caseId}/${decision ? "decision" : "submit"}`, {
        method: "POST",
        body: decision ? JSON.stringify({ decision }) : undefined,
      }, token);
      setNotice(decision === "APPROVE" ? "Case approved." : decision === "REJECT" ? "Case rejected." : "Case submitted.");
      await refresh();
    });
  }

  function openTimeline(id: string) {
    setTimeline(null);
    void run(async () => {
      const { items } = await apiFetch<{ items: CameraEvent[] }>(`/v1/cases/${id}/timeline`, {}, token);
      setTimeline({ id, items });
    });
  }

  if (!mayView) return <p>Your account does not have the investigator or approver role.</p>;
  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <header className="space-y-2">
        <p className="text-sm font-medium text-sky-300">Investigation workspace</p>
        <h1 className="text-3xl font-semibold">Incident cases</h1>
        {warehouse && <p className="text-sm text-slate-300">Review camera events by zone and time. This mode does not identify people or display video.</p>}
      </header>
      {error && <p role="alert" className="rounded bg-red-950 p-3 text-red-200">{error}</p>}
      {notice && <p role="status" className="text-emerald-300">{notice}</p>}
      {role === "INVESTIGATOR" && (
        <form onSubmit={create} className="grid gap-4 rounded-xl border border-slate-800 bg-slate-900 p-5 sm:grid-cols-2">
          <h2 className="text-lg font-semibold sm:col-span-2">Open a case</h2>
          <label>Site<select className={inputClass} value={site} onChange={(e) => setSite(e.target.value)} required>
            {!siteScope.length && <option value="">No assigned sites</option>}
            {siteScope.map((id) => <option key={id}>{id}</option>)}
          </select></label>
          <label>Zone<input className={inputClass} value={zone} onChange={(e) => setZone(e.target.value)} required /></label>
          <label>From (local time)<input className={inputClass} type="datetime-local" value={start} onChange={(e) => setStart(e.target.value)} required /></label>
          <label>To (local time)<input className={inputClass} type="datetime-local" value={end} onChange={(e) => setEnd(e.target.value)} required /></label>
          <label className="sm:col-span-2">Investigation reason<input className={inputClass} value={reason} onChange={(e) => setReason(e.target.value)} required maxLength={500} /></label>
          <button disabled={busy || !siteScope.length} className={buttonClass}>Open case</button>
        </form>
      )}
      <section aria-label="Cases" className="space-y-3">
        <h2 className="text-lg font-semibold">Cases ({cases.length})</h2>
        {cases.length === 0 && <p className="text-slate-400">No cases at your assigned sites.</p>}
        {cases.map((c) => (
          <article key={c.case_id} className="rounded-xl border border-slate-800 bg-slate-900 p-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div><h3 className="font-medium">{c.reason}</h3><p className="text-sm text-slate-400">{c.site_id} · {c.status.replace(/_/g, " ")}</p></div>
              <div className="flex flex-wrap gap-2">
                {c.status === "DRAFT" && role === "INVESTIGATOR" && <button disabled={busy} className={buttonClass} onClick={() => transition(c.case_id)}>Submit for approval</button>}
                {c.status === "PENDING_APPROVAL" && role === "APPROVER" && <>
                  <button disabled={busy} className={buttonClass} onClick={() => transition(c.case_id, "APPROVE")}>Approve</button>
                  <button disabled={busy} className={buttonClass} onClick={() => transition(c.case_id, "REJECT")}>Reject</button>
                </>}
                {warehouse && c.status === "APPROVED" && <button disabled={busy} className={buttonClass} onClick={() => openTimeline(c.case_id)}>View timeline</button>}
              </div>
            </div>
            {timeline?.id === c.case_id && <div className="mt-4 border-t border-slate-700 pt-4">
              <h4 className="font-medium">Camera event timeline</h4>
              {timeline.items.length === 0 ? <p className="mt-2 text-slate-400">No events in this window.</p> :
                <ol className="mt-2 space-y-2">{timeline.items.map((item) => (
                  <li key={item.event_id} className="rounded bg-slate-950 p-3 text-sm">
                    <span className="font-medium">{eventLabels[item.event_type]}</span>
                    <p className="text-slate-300">{item.camera_id} · {item.zone_id}</p>
                    {item.event_type === "PACKAGE_CANDIDATE" &&
                      <p className="text-amber-300">Unverified local search result. Review the original clip.</p>}
                    <time className="text-slate-400" dateTime={item.ts_start}>{new Date(item.ts_start).toLocaleString()}</time>
                  </li>
                ))}</ol>}
            </div>}
          </article>
        ))}
      </section>
    </div>
  );
}
