import { useState, type FormEvent } from "react";
import { apiFetch } from "../api/client";
import { useAuth } from "../auth/AuthContext";

export function EnrolPage() {
  const { token } = useAuth();
  const [fullName, setFullName] = useState("");
  const [personType, setPersonType] = useState<"EMPLOYEE" | "VISITOR" | "CONTRACTOR">("EMPLOYEE");
  const [result, setResult] = useState<string | null>(null);

  async function handleCreate(e: FormEvent) {
    e.preventDefault();
    if (!token) return;
    const res = await apiFetch<{ person_id: string; status: string }>(
      "/v1/enrolments",
      {
        method: "POST",
        body: JSON.stringify({ full_name: fullName, person_type: personType }),
      },
      token
    );
    setResult(`Created ${res.person_id} (${res.status})`);
  }

  return (
    <div className="max-w-lg space-y-4">
      <h1 className="text-xl font-semibold">Enrolment Wizard</h1>
      <form onSubmit={handleCreate} className="space-y-3 rounded-lg border border-slate-800 bg-slate-900 p-4">
        <label className="block text-sm">
          Full Name
          <input
            className="mt-1 w-full rounded border border-slate-700 bg-slate-950 px-3 py-2"
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            required
          />
        </label>
        <label className="block text-sm">
          Type
          <select
            className="mt-1 w-full rounded border border-slate-700 bg-slate-950 px-3 py-2"
            value={personType}
            onChange={(e) => setPersonType(e.target.value as "EMPLOYEE" | "VISITOR" | "CONTRACTOR")}
          >
            <option value="EMPLOYEE">Employee</option>
            <option value="VISITOR">Visitor (time-limited)</option>
            <option value="CONTRACTOR">Contractor</option>
          </select>
        </label>
        <button className="rounded bg-sky-600 px-4 py-2 text-sm font-medium hover:bg-sky-500">
          Create Draft Enrolment
        </button>
      </form>
      {result && <p className="text-sm text-emerald-300">{result}</p>}
    </div>
  );
}
