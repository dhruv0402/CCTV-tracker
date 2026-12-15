"""Tier 2: render per-camera pseudo-views (boxes + track IDs + burned-in timestamp, no faces)."""

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np


def render_camera_views(
    sim_dir: Path = Path("sim/output"),
    out_dir: Path = Path("sim/output/cameras"),
    max_frames_per_cam: int = 30,
) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    layout = json.loads((sim_dir / "factory_layout.json").read_text(encoding="utf-8"))
    visits_by_cam: dict[str, list[dict[str, str]]] = defaultdict(list)
    with (sim_dir / "ground_truth_visits.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            visits_by_cam[row["camera_id"]].append(row)

    written: list[Path] = []
    for cam in layout.get("cameras", []):
        cid = cam["camera_id"]
        out_path = out_dir / f"{cid}.mp4"
        writer = cv2.VideoWriter(str(out_path), cv2.VideoWriter_fourcc(*"mp4v"), 5.0, (320, 240))
        rows = visits_by_cam.get(cid, [])[:max_frames_per_cam]
        for idx in range(max(5, len(rows))):
            frame = np.full((240, 320, 3), 30, dtype=np.uint8)
            ts_label = (
                rows[idx].get("ts_start") or rows[idx].get("enter_ts") or "2026-12-07T09:00:00"
                if idx < len(rows)
                else "2026-12-07T09:00:00"
            )
            cv2.putText(
                frame,
                f"{cid} | {ts_label[:19]}",
                (8, 20),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.4,
                (220, 220, 220),
                1,
            )
            if idx < len(rows):
                x = 40 + (idx * 17) % 180
                cv2.rectangle(frame, (x, 70), (x + 50, 170), (0, 200, 120), 2)
                cv2.putText(
                    frame,
                    f"t_{idx}",
                    (x, 65),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.4,
                    (0, 200, 120),
                    1,
                )
            writer.write(frame)
        writer.release()
        written.append(out_path)
    return written


def main() -> None:
    parser = argparse.ArgumentParser(description="Render Tier 2 per-camera pseudo-views.")
    parser.add_argument("--sim-dir", type=Path, default=Path("sim/output"))
    parser.add_argument("--out-dir", type=Path, default=Path("sim/output/cameras"))
    args = parser.parse_args()
    files = render_camera_views(args.sim_dir, args.out_dir)
    print(f"Rendered {len(files)} camera pseudo-views to {args.out_dir}")


if __name__ == "__main__":
    main()
