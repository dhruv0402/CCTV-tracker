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
  door_controlled?: boolean;
}

interface LayoutData {
  site_id: string;
  zones: Zone[];
  cameras: Camera[];
}

interface ZoneRect {
  x: number;
  y: number;
  w: number;
  h: number;
}

const PLANT_BLUEPRINT: Record<string, ZoneRect> = {
  "Z-GATE": { x: 20, y: 20, w: 180, h: 110 },
  "Z-RECEP": { x: 220, y: 20, w: 190, h: 110 },
  "Z-ADMIN": { x: 430, y: 20, w: 190, h: 110 },
  "Z-CANTEEN": { x: 640, y: 20, w: 200, h: 110 },
  "Z-CORR1": { x: 20, y: 150, w: 820, h: 80 },
  "Z-ASM-A": { x: 20, y: 250, w: 260, h: 140 },
  "Z-ASM-B": { x: 300, y: 250, w: 260, h: 140 },
  "Z-DOCK": { x: 580, y: 250, w: 260, h: 140 },
  "Z-QC": { x: 20, y: 410, w: 200, h: 115 },
  "Z-STORES": { x: 240, y: 410, w: 200, h: 115 },
  "Z-SERVER": { x: 460, y: 410, w: 180, h: 115 },
  "Z-REST": { x: 660, y: 410, w: 180, h: 115 },
};

function zoneColors(z: Zone): { fill: string; stroke: string; badge: string } {
  if (!z.recognition_enabled) {
    return { fill: "#4c0519", stroke: "#f43f5e", badge: "EXCLUDED" };
  }
  if (z.sensitivity === "CRITICAL") {
    return { fill: "#451a03", stroke: "#f59e0b", badge: "CRITICAL" };
  }
  if (z.sensitivity === "RESTRICTED") {
    return { fill: "#1e1b4b", stroke: "#818cf8", badge: "RESTRICTED" };
  }
  return { fill: "#0f172a", stroke: "#38bdf8", badge: "GENERAL" };
}

export function LayoutPage() {
  const { token } = useAuth();
  const [layout, setLayout] = useState<LayoutData | null>(null);
  const [selectedZoneId, setSelectedZoneId] = useState<string | null>(null);

  useEffect(() => {
    if (!token) return;
    void apiFetch<LayoutData>("/v1/layout", {}, token).then(setLayout);
  }, [token]);

  if (!layout) return <p className="text-sm text-slate-400">Loading office/factory layout...</p>;

  const selectedZone = layout.zones.find((z) => z.zone_id === selectedZoneId) ?? null;
  const selectedCams = selectedZone
    ? layout.cameras.filter((c) => c.zone_id === selectedZone.zone_id)
    : [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold">Virtual Factory Floor Plan ({layout.site_id})</h1>
          <p className="text-xs text-slate-400">
            Click any zone to inspect cameras and privacy/recognition policy.
          </p>
        </div>
        <div className="flex flex-wrap gap-3 text-xs text-slate-300">
          <span className="flex items-center gap-1.5">
            <span className="inline-block h-2.5 w-2.5 rounded-sm bg-sky-400" /> General
          </span>
          <span className="flex items-center gap-1.5">
            <span className="inline-block h-2.5 w-2.5 rounded-sm bg-indigo-400" /> Restricted
          </span>
          <span className="flex items-center gap-1.5">
            <span className="inline-block h-2.5 w-2.5 rounded-sm bg-amber-400" /> Critical
          </span>
          <span className="flex items-center gap-1.5">
            <span className="inline-block h-2.5 w-2.5 rounded-sm bg-rose-500" /> Excluded (No Storage)
          </span>
        </div>
      </div>

      {/* Interactive 2D SVG Factory Blueprint */}
      <div className="rounded-xl border border-slate-800 bg-slate-950 p-4 shadow-lg">
        <svg viewBox="0 0 860 545" className="h-auto w-full select-none">
          <defs>
            <pattern id="excludedHatch" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
              <line x1="0" y1="0" x2="0" y2="8" stroke="#f43f5e" strokeWidth="1.5" strokeOpacity="0.35" />
            </pattern>
          </defs>
          <rect x="0" y="0" width="860" height="545" rx="10" fill="#020617" />
          {layout.zones.map((z, idx) => {
            const rect = PLANT_BLUEPRINT[z.zone_id] ?? {
              x: 20 + (idx % 4) * 210,
              y: 20 + Math.floor(idx / 4) * 140,
              w: 190,
              h: 115,
            };
            const { fill, stroke, badge } = zoneColors(z);
            const cams = layout.cameras.filter((c) => c.zone_id === z.zone_id);
            const isSelected = selectedZoneId === z.zone_id;

            return (
              <g
                key={z.zone_id}
                onClick={() => setSelectedZoneId(isSelected ? null : z.zone_id)}
                className="cursor-pointer"
              >
                <rect
                  x={rect.x}
                  y={rect.y}
                  width={rect.w}
                  height={rect.h}
                  rx="8"
                  fill={fill}
                  stroke={isSelected ? "#ffffff" : stroke}
                  strokeWidth={isSelected ? 3 : 1.5}
                />
                {!z.recognition_enabled && (
                  <rect
                    x={rect.x}
                    y={rect.y}
                    width={rect.w}
                    height={rect.h}
                    rx="8"
                    fill="url(#excludedHatch)"
                  />
                )}
                <text
                  x={rect.x + 12}
                  y={rect.y + 24}
                  fill="#f8fafc"
                  fontSize="13"
                  fontWeight="600"
                >
                  {z.name}
                </text>
                <text x={rect.x + 12} y={rect.y + 42} fill="#94a3b8" fontSize="10">
                  {z.zone_id} • {badge}
                </text>
                {cams.map((c, cIdx) => {
                  const cx = rect.x + 22 + (cIdx % 3) * 62;
                  const cy = rect.y + rect.h - 24 - Math.floor(cIdx / 3) * 22;
                  return (
                    <g key={c.camera_id}>
                      <circle
                        cx={cx}
                        cy={cy}
                        r="6"
                        fill={c.door_controlled ? "#f59e0b" : "#38bdf8"}
                      />
                      <text x={cx + 10} y={cy + 3.5} fill="#e2e8f0" fontSize="9.5">
                        {c.camera_id}
                      </text>
                    </g>
                  );
                })}
                {!z.recognition_enabled && (
                  <text
                    x={rect.x + 12}
                    y={rect.y + rect.h - 14}
                    fill="#fda4af"
                    fontSize="9.5"
                    fontWeight="600"
                  >
                    Dropped at ingestion
                  </text>
                )}
              </g>
            );
          })}
        </svg>
      </div>

      {/* Selected Zone Details Panel */}
      {selectedZone && (
        <div className="rounded-lg border border-sky-500/40 bg-slate-900 p-4">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold">
              {selectedZone.name} ({selectedZone.zone_id})
            </h2>
            <span className="rounded bg-slate-800 px-2 py-0.5 text-xs">
              {selectedZone.recognition_enabled ? selectedZone.sensitivity : "EXCLUDED"}
            </span>
          </div>
          <p className="mt-1 text-xs text-slate-400">
            {selectedZone.recognition_enabled
              ? "Active recognition zone — candidate matches require human verification."
              : "Hard Rule 4: Frames from this zone are dropped at ingestion; nothing is stored."}
          </p>
          <div className="mt-3 flex flex-wrap gap-2">
            {selectedCams.length > 0 ? (
              selectedCams.map((c) => (
                <div
                  key={c.camera_id}
                  className="rounded border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs"
                >
                  📷 <span className="font-medium">{c.camera_id}</span> • {c.camera_class}
                  {c.door_controlled ? " • 🚪 Door-controlled" : ""}
                </div>
              ))
            ) : (
              <span className="text-xs text-slate-500">No cameras assigned</span>
            )}
          </div>
        </div>
      )}

      {/* Zone Card Grid */}
      <div className="grid gap-4 md:grid-cols-3">
        {layout.zones.map((z) => {
          const cams = layout.cameras.filter((c) => c.zone_id === z.zone_id);
          return (
            <div
              key={z.zone_id}
              onClick={() => setSelectedZoneId(z.zone_id)}
              className={`cursor-pointer rounded-lg border p-4 transition hover:border-sky-500/50 ${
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
                    {c.door_controlled ? " • 🚪" : ""}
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
