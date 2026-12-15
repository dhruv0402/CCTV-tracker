import { useState } from "react";
import { apiFetch } from "../api/client";
import { useAuth } from "../auth/AuthContext";

export function AuditPage() {
  const { token } = useAuth();
  const [rows, setRows] = useState<Array<{ id: number; action: string; actor_role: string | null }>>([]);
  const [verifyMsg, setVerifyMsg] = useState<string | null>(null);

  async function loadAudit() {
    if (!token) return;
    const res = await apiFetch<{ rows: Array<{ id: number; action: string; actor_role: string | null }> }>(
      "/v1/audit",
      {},
      token
    );
    setRows(res.rows);
  }

  async function verifyChain() {
    if (!token) return;
    const res = await apiFetch<{ ok: boolean; checked: number; first_broken_id: number | null }>(
      "/v1/audit/verify",
      {},
      token
    );
    setVerifyMsg(res.ok ? `Chain OK (${res.checked} rows)` : `BROKEN at id ${res.first_broken_id}`);
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">Audit Log</h1>
        <div className="flex gap-2">
          <button onClick={() => void loadAudit()} className="rounded bg-slate-800 px-3 py-1.5 text-sm">
            Refresh
          </button>
          <button onClick={() => void verifyChain()} className="rounded bg-sky-600 px-3 py-1.5 text-sm">
            Verify Chain
          </button>
        </div>
      </div>
      {verifyMsg && <p className="rounded bg-slate-800 p-2 text-sm text-emerald-300">{verifyMsg}</p>}
      <table className="w-full text-left text-sm">
        <thead className="border-b border-slate-800 text-slate-400">
          <tr>
            <th className="py-2">ID</th>
            <th className="py-2">Action</th>
            <th className="py-2">Role</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id} className="border-b border-slate-900">
              <td className="py-2 font-mono">{r.id}</td>
              <td className="py-2">{r.action}</td>
              <td className="py-2">{r.actor_role ?? "SYSTEM"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
