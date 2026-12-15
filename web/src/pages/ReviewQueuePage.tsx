import { useEffect, useState } from "react";
import { apiFetch, type ReviewItem } from "../api/client";
import { useAuth } from "../auth/AuthContext";

export function ReviewQueuePage() {
  const { token } = useAuth();
  const [items, setItems] = useState<ReviewItem[]>([]);
  const [reveal, setReveal] = useState(false);
  const [selectedIdx, setSelectedIdx] = useState(0);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  async function loadQueue(revealFaces: boolean) {
    if (!token) return;
    const data = await apiFetch<{ items: ReviewItem[] }>(
      `/v1/review/queue?reveal=${revealFaces}`,
      {},
      token
    );
    setItems(data.items);
  }

  useEffect(() => {
    void loadQueue(reveal);
  }, [token, reveal]);

  async function submitDecision(sightingId: string, decision: "CONFIRM" | "REJECT" | "UNKNOWN") {
    if (!token) return;
    await apiFetch(
      `/v1/sightings/${sightingId}/review`,
      { method: "POST", body: JSON.stringify({ decision }) },
      token
    );
    setStatusMsg(`Recorded ${decision} for ${sightingId}`);
    await loadQueue(reveal);
  }

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      const tag = (e.target as HTMLElement | null)?.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      const current = items[selectedIdx];
      if (!current) return;
      if (e.key === "c" || e.key === "C") void submitDecision(current.sighting_id, "CONFIRM");
      if (e.key === "r" || e.key === "R") void submitDecision(current.sighting_id, "REJECT");
      if (e.key === "u" || e.key === "U") void submitDecision(current.sighting_id, "UNKNOWN");
      if (e.key === "n" || e.key === "N") {
        setSelectedIdx((i) => Math.min(items.length - 1, i + 1));
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold">Review Queue</h1>
          <p className="text-xs text-slate-400">
            Shortcuts: [C] Confirm · [R] Reject · [U] Unknown · [N] Next
          </p>
        </div>
        <button
          onClick={() => setReveal((v) => !v)}
          className="rounded border border-slate-700 px-3 py-1.5 text-sm hover:bg-slate-800"
        >
          {reveal ? "Blur Faces" : "Reveal Faces (Audited)"}
        </button>
      </div>
      {statusMsg && <p className="rounded bg-slate-800 p-2 text-sm text-sky-300">{statusMsg}</p>}
      <div className="grid gap-3 md:grid-cols-2">
        {items.map((item, idx) => (
          <div
            key={item.sighting_id}
            onClick={() => setSelectedIdx(idx)}
            className={`rounded-lg border p-4 ${
              idx === selectedIdx ? "border-sky-500 bg-slate-900" : "border-slate-800 bg-slate-900/50"
            }`}
          >
            <div className="flex items-center justify-between">
              <span className="font-mono text-sm">{item.sighting_id}</span>
              <span
                className={`rounded px-2 py-0.5 text-xs font-medium ${
                  item.verification_state === "UNVERIFIED"
                    ? "bg-amber-950 text-amber-300"
                    : "bg-emerald-950 text-emerald-300"
                }`}
              >
                {item.verification_state === "UNVERIFIED" ? "Unverified" : item.verification_state}
              </span>
            </div>
            <div className="mt-2 flex items-center gap-3">
              <div
                className={`flex h-16 w-16 items-center justify-center rounded bg-slate-800 text-xs ${
                  item.blurred ? "blur-sm" : ""
                }`}
              >
                {item.display_label}
              </div>
              <div className="text-sm text-slate-300">
                <div>Status: {item.machine_status}</div>
                <div>Score: {item.match_score ?? "N/A"}</div>
              </div>
            </div>
            <div className="mt-3 flex gap-2">
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  void submitDecision(item.sighting_id, "CONFIRM");
                }}
                className="rounded bg-emerald-700 px-2.5 py-1 text-xs hover:bg-emerald-600"
              >
                Confirm (C)
              </button>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  void submitDecision(item.sighting_id, "REJECT");
                }}
                className="rounded bg-rose-700 px-2.5 py-1 text-xs hover:bg-rose-600"
              >
                Reject (R)
              </button>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  void submitDecision(item.sighting_id, "UNKNOWN");
                }}
                className="rounded bg-slate-700 px-2.5 py-1 text-xs hover:bg-slate-600"
              >
                Unknown (U)
              </button>
            </div>
          </div>
        ))}
        {items.length === 0 && (
          <p className="text-sm text-slate-400">No sightings in review queue.</p>
        )}
      </div>
    </div>
  );
}
