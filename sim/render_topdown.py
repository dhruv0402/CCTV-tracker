#!/usr/bin/env python3
"""
Tier 2: top-down time-lapse of the mock factory day, drawn from ground_truth_visits.csv.
Shows zones, camera positions, and every (fictional) person moving. Incident actors are ringed.

Usage: python sim/render_topdown.py --data sim/output --out sim/output/topdown_timelapse.mp4 [--sec-per-frame 30] [--fps 12]
Needs: opencv-python, numpy (and ffmpeg only if you want H.264 re-encoding for browsers).
"""

import argparse, bisect, csv, hashlib, json
from datetime import datetime
from pathlib import Path
import cv2
import numpy as np

W, H = 1280, 720
RECT = {  # zone -> x, y, w, h   (schematic, not to scale)
    "Z-GATE": (20, 300, 120, 120),
    "Z-RECEP": (160, 300, 140, 120),
    "Z-CORR1": (320, 330, 560, 60),
    "Z-ADMIN": (330, 200, 160, 110),
    "Z-CANTEEN": (510, 200, 160, 110),
    "Z-QC": (690, 200, 160, 110),
    "Z-REST": (870, 200, 90, 110),
    "Z-ASM-A": (330, 410, 200, 200),
    "Z-ASM-B": (550, 410, 200, 200),
    "Z-DOCK": (770, 410, 200, 200),
    "Z-STORES": (900, 320, 170, 80),
    "Z-SERVER": (1000, 200, 220, 110),
}
SENS_COL = {"GENERAL": (160, 160, 160), "RESTRICTED": (0, 150, 255), "CRITICAL": (60, 60, 230)}
DEPT_COL = {
    "Production": (230, 160, 60),
    "Quality": (90, 200, 90),
    "Stores": (60, 190, 230),
    "Logistics": (200, 120, 200),
    "IT": (230, 230, 80),
    "Admin": (160, 160, 255),
    "Security": (80, 80, 255),
    "Visitor": (255, 255, 255),
}


def jitter(code, zone):
    h = hashlib.md5(f"{code}{zone}".encode()).digest()
    x, y, w, hh = RECT[zone]
    return x + 12 + (h[0] / 255) * (w - 24), y + 22 + (h[1] / 255) * max(1, hh - 34)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="sim/output")
    ap.add_argument("--out", default="sim/output/topdown_timelapse.mp4")
    ap.add_argument("--sec-per-frame", type=float, default=30)
    ap.add_argument("--fps", type=int, default=12)
    a = ap.parse_args()
    d = Path(a.data)
    layout = json.loads((d / "factory_layout.json").read_text())
    sens = {z["zone_id"]: z["sensitivity"] for z in layout["zones"]}
    excl = {z["zone_id"] for z in layout["zones"] if not z["recognition_enabled"]}
    names = {z["zone_id"]: z["name"] for z in layout["zones"]}
    dept = {}
    for f in ("employees.csv", "visitors.csv"):
        for r in csv.DictReader(open(d / f)):
            dept[r["employee_code"]] = r["department"]
    scen = json.loads((d / "incident_scenarios.json").read_text())
    actors = set()
    for s in scen:
        actors |= set(s.get("expected_tailgaters", []) + s.get("expected_unknown_persons", []))
    tracks = {}
    for r in csv.DictReader(open(d / "ground_truth_visits.csv")):
        tracks.setdefault(r["person_ref"], []).append(
            (
                datetime.fromisoformat(r["ts_enter"]).timestamp(),
                datetime.fromisoformat(r["ts_leave"]).timestamp(),
                r["zone_id"],
            )
        )
    for v in tracks.values():
        v.sort()
    starts = {c: [t[0] for t in v] for c, v in tracks.items()}
    t0 = min(v[0][0] for v in tracks.values()) - 120
    t1 = max(v[-1][1] for v in tracks.values()) + 60
    tz_off = datetime.fromisoformat(
        next(csv.DictReader(open(d / "ground_truth_visits.csv")))["ts_enter"]
    ).utcoffset()

    base = np.full((H, W, 3), 28, np.uint8)
    for z, (x, y, w, h) in RECT.items():
        col = SENS_COL[sens[z]]
        cv2.rectangle(base, (x, y), (x + w, y + h), (45, 45, 45), -1)
        cv2.rectangle(base, (x, y), (x + w, y + h), (110, 110, 110) if z in excl else col, 2)
        cv2.putText(
            base,
            names[z] + (" [excluded]" if z in excl else ""),
            (x + 5, y + 15),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.4,
            (210, 210, 210),
            1,
            cv2.LINE_AA,
        )
    for c in layout["cameras"]:
        x, y, w, h = RECT[c["zone_id"]]
        cx, cy = x + w - 14, y + h - 10
        cv2.drawMarker(
            base,
            (cx, cy),
            (0, 215, 255) if c["zone_id"] not in excl else (0, 0, 255),
            cv2.MARKER_TRIANGLE_UP,
            12,
            2,
        )
        cv2.putText(
            base,
            c["camera_id"][-2:],
            (cx - 24, cy + 4),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.32,
            (0, 215, 255),
            1,
            cv2.LINE_AA,
        )
    cv2.putText(
        base,
        "Mock Plant 1 - top-down time-lapse (all people fictional)",
        (20, 30),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (230, 230, 230),
        1,
        cv2.LINE_AA,
    )
    lx = 20
    for k, col in DEPT_COL.items():
        cv2.circle(base, (lx, 690), 6, col, -1)
        cv2.putText(
            base, k, (lx + 10, 694), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200, 200, 200), 1, cv2.LINE_AA
        )
        lx += 20 + 9 * len(k)
    cv2.putText(
        base,
        "ringed = scripted incident actor",
        (lx + 20, 694),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.4,
        (0, 215, 255),
        1,
        cv2.LINE_AA,
    )

    def pos(code, t):
        v, st = tracks[code], starts[code]
        i = bisect.bisect_right(st, t) - 1
        if i < 0 or t > v[-1][1]:
            return None
        e, l, z = v[i]
        if t <= l:
            return jitter(code, z)
        if i + 1 < len(v):
            e2, _, z2 = v[i + 1]
            f = (t - l) / max(1e-6, e2 - l)
            (xa, ya), (xb, yb) = jitter(code, z), jitter(code, z2)
            return xa + (xb - xa) * f, ya + (yb - ya) * f
        return None

    vw = cv2.VideoWriter(a.out, cv2.VideoWriter_fourcc(*"mp4v"), a.fps, (W, H))
    t, n = t0, 0
    while t < t1:
        fr = base.copy()
        on_site = 0
        for code in tracks:
            p = pos(code, t)
            if p is None:
                continue
            on_site += 1
            col = DEPT_COL[dept.get(code, "Visitor")]
            c = (int(p[0]), int(p[1]))
            cv2.circle(fr, c, 4, col, -1)
            if code in actors:
                cv2.circle(fr, c, 9, (0, 215, 255), 2)
        clock = (
            datetime.fromtimestamp(t, tz=None)
            if tz_off is None
            else datetime.utcfromtimestamp(t + tz_off.total_seconds())
        )
        cv2.putText(
            fr,
            clock.strftime("%H:%M"),
            (1130, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            1.0,
            (255, 255, 255),
            2,
            cv2.LINE_AA,
        )
        cv2.putText(
            fr,
            f"on site: {on_site}",
            (1130, 70),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (200, 200, 200),
            1,
            cv2.LINE_AA,
        )
        vw.write(fr)
        t += a.sec_per_frame
        n += 1
    vw.release()
    print(f"wrote {a.out}: {n} frames, {n / a.fps:.0f}s")


if __name__ == "__main__":
    main()
