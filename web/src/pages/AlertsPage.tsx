import { useEffect, useState } from "react";
import { apiFetch } from "../api/client";
import { useAuth } from "../auth/AuthContext";

interface AlertItem {
  alert_id: string;
  zone_id: string;
  sighting_id: string;
  message: string;
  ts: string;
}

export function AlertsPage() {
  const { token } = useAuth();
  const [items, setItems] = useState<AlertItem[]>([]);

  useEffect(() => {
    if (!token) return;
    void apiFetch<{ items: AlertItem[] }>("/v1/alerts", {}, token).then((d) => setItems(d.items));
  }, [token]);

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Alerts (Unidentified &amp; Restricted Zones)</h1>
      <div className="space-y-2">
        {items.map((a) => (
          <div key={a.alert_id} className="rounded-lg border border-amber-800/60 bg-slate-900 p-3">
            <div className="flex items-center justify-between text-xs text-slate-400">
              <span>Zone: {a.zone_id}</span>
              <span>Sighting: {a.sighting_id}</span>
            </div>
            <p className="mt-1 text-sm text-amber-300">{a.message}</p>
          </div>
        ))}
        {items.length === 0 && <p className="text-sm text-slate-400">No active alerts.</p>}
      </div>
    </div>
  );
}
