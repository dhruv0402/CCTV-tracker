export function AdminPage() {
  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Admin Console</h1>
      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-lg border border-slate-800 bg-slate-900 p-4">
          <h2 className="font-medium">Cameras & Zones</h2>
          <p className="mt-1 text-sm text-slate-400">
            Configure camera classes, zone sensitivity, and excluded zones (dropped at ingestion).
          </p>
        </div>
        <div className="rounded-lg border border-slate-800 bg-slate-900 p-4">
          <h2 className="font-medium">Recognition Thresholds & Policy</h2>
          <p className="mt-1 text-sm text-slate-400">
            Versioned t_high, t_low, margin, retention windows, and break-glass toggle.
          </p>
        </div>
      </div>
    </div>
  );
}
