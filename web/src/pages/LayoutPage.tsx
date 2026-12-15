import { useEffect, useState } from "react";
import { apiFetch } from "../api/client";
import { useAuth } from "../auth/AuthContext";

interface Zone {
  zone_id: string;
  name: string;
  sensitivity: string;
  recognition_enabled: boolean;
}

interface Camera {
  camera_id: string;
  zone_id: string;
  name?: string;
  camera_class: string;
}

interface LayoutData {
  site_id: string;
  zones: Zone[];
  cameras: Camera[];
}

export function LayoutPage() {
  const { token } = useAuth();
  const [layout, setLayout] = useState<LayoutData | null>(null);

  useEffect(() => {
    if (!token) return;
    void apiFetch<LayoutData>("/v1/layout", {}, token).then(setLayout);
  }, [token]);

  if (!layout) return <p className="text-sm text-slate-400">Loading office/factory layout...</p>;

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Office / Factory Floor Plan ({layout.site_id})</h1>
      <div className="grid gap-4 md:grid-cols-3">
        {layout.zones.map((z) => {
          const cams = layout.cameras.filter((c) => c.zone_id === z.zone_id);
          return (
            <div
              key={z.zone_id}
              className={`rounded-lg border p-4 ${
                z.recognition_enabled
                  ? "border-slate-800 bg-slate-900"
                  : "border-rose-900/60 bg-rose-950/20"
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="font-medium">{z.name}</span>
                <span className="rounded bg-slate-800 px-2 py-0.5 text-xs">{z.sensitivity}</span>
              </div>
              {!z.recognition_enabled && (
                <p className="mt-1 text-xs text-rose-400">
                  Excluded Zone — Recognition Disabled at Ingestion
                </p>
              )}
              <div className="mt-3 space-y-1">
                {cams.map((c) => (
                  <div key={c.camera_id} className="rounded bg-slate-950 px-2 py-1 text-xs">
                    📷 {c.camera_id} ({c.camera_class})
                  </div>
                ))}
                {cams.length === 0 && <p className="text-xs text-slate-500">No cameras</p>}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
