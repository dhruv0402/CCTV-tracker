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

export function CasesPage() {
  const { token } = useAuth();
  const [reason, setReason] = useState("");
  const [zoneId, setZoneId] = useState("z-stores");
  const [cases, setCases] = useState<CaseItem[]>([]);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  async function refresh() {
    if (!token) return;
    const res = await apiFetch<{ items: CaseItem[] }>("/v1/cases", {}, token);
    setCases(res.items);
  }

  useEffect(() => {
    void refresh();
  }, [token]);

  async function handleCreate(e: FormEvent) {
    e.preventDefault();
    if (!token) return;
    const now = new Date();
    const start = new Date(now.getTime() - 3600_000).toISOString();
    const end = now.toISOString();
    const res = await apiFetch<{ case_id: string; status: string }>(
      "/v1/cases",
      {
        method: "POST",
        body: JSON.stringify({
          site_id: "plant-1",
          reason,
          window_start: start,
          window_end: end,
          scope_zone_ids: [zoneId],
        }),
      },
      token
    );
    setStatusMsg(`Opened case: ${res.case_id} (${res.status})`);
    setReason("");
    await refresh();
  }

  async function submitCase(caseId: string) {
    if (!token) return;
    const res = await apiFetch<{ case_id: string; status: string }>(
      `/v1/cases/${caseId}/submit`,
      { method: "POST" },
      token
    );
    setStatusMsg(`Submitted ${res.case_id} → ${res.status}`);
    await refresh();
  }

  async function decideCase(caseId: string, decision: "APPROVE" | "REJECT") {
    if (!token) return;
    const res = await apiFetch<{ case_id: string; status: string }>(
      `/v1/cases/${caseId}/decision`,
      { method: "POST", body: JSON.stringify({ decision }) },
      token
    );
    setStatusMsg(`Decision on ${res.case_id} → ${res.status}`);
    await refresh();
  }

  return (
    <div className="max-w-3xl space-y-6">
      <h1 className="text-xl font-semibold">Incident Cases</h1>
      <form
        onSubmit={handleCreate}
        className="space-y-3 rounded-lg border border-slate-800 bg-slate-900 p-4"
      >
        <label className="block text-sm">
          Investigation Reason (required)
          <input
            className="mt-1 w-full rounded border border-slate-700 bg-slate-950 px-3 py-2"
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            required
          />
        </label>
        <label className="block text-sm">
          Scope Zone ID
          <input
            className="mt-1 w-full rounded border border-slate-700 bg-slate-950 px-3 py-2"
            value={zoneId}
            onChange={(e) => setZoneId(e.target.value)}
            required
          />
        </label>
        <button className="rounded bg-sky-600 px-4 py-2 text-sm font-medium hover:bg-sky-500">
          Open Case (Draft)
        </button>
      </form>
      {statusMsg && <p className="text-sm text-emerald-300">{statusMsg}</p>}
      <div className="space-y-2">
        <h2 className="text-sm font-medium text-slate-300">Cases ({cases.length})</h2>
        {cases.map((c) => (
          <div
            key={c.case_id}
            className="flex items-center justify-between rounded border border-slate-800 bg-slate-900 p-3 text-sm"
          >
            <div>
              <div className="font-medium">{c.reason}</div>
              <div className="text-xs text-slate-400">
                {c.case_id} • {c.status}
              </div>
            </div>
            <div className="flex gap-2">
              {c.status === "DRAFT" && (
                <button
                  onClick={() => void submitCase(c.case_id)}
                  className="rounded bg-amber-600 px-3 py-1 text-xs hover:bg-amber-500"
                >
                  Submit
                </button>
              )}
              {c.status === "PENDING_APPROVAL" && (
                <>
                  <button
                    onClick={() => void decideCase(c.case_id, "APPROVE")}
                    className="rounded bg-emerald-600 px-3 py-1 text-xs hover:bg-emerald-500"
                  >
                    Approve
                  </button>
                  <button
                    onClick={() => void decideCase(c.case_id, "REJECT")}
                    className="rounded bg-rose-600 px-3 py-1 text-xs hover:bg-rose-500"
                  >
                    Reject
                  </button>
                </>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
