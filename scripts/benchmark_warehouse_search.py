"""Deterministic, synthetic benchmark; never reads workplace footage."""

import json
import statistics
import tempfile
from pathlib import Path

import cv2
import numpy as np

from siona_trace.perception.warehouse_search import CandidateWindow, scan_video

FPS = 16
SECONDS = 6
SCENES = (
    "box",
    "low_contrast",
    "partial_occlusion",
    "rotated_box",
    "empty",
    "round_object",
    "light_switch",
    "lookalike_panel",
)
POSITIVES = {"box", "low_contrast", "partial_occlusion", "rotated_box"}


def make_video(path: Path, scene: str, seed: int, *, w: int = 640, h: int = 360, n: int = 96):
    """Return independently chosen ground-truth interval; shapes contain no people."""
    rng = np.random.default_rng(seed)
    begin = int(rng.integers(25, 35))
    end = begin + int(rng.integers(28, 39))
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"MJPG"), FPS, (w, h))
    if not writer.isOpened():
        raise RuntimeError("Synthetic codec unavailable")
    base = int(rng.integers(25, 65))
    try:
        for i in range(n):
            frame = np.full((h, w, 3), base, dtype=np.uint8)
            cv2.line(frame, (0, int(h * 0.76)), (w, int(h * 0.76)), (base + 5,) * 3, 2)
            if scene == "light_switch" and i >= begin:
                frame[:] = base + 95
            if begin <= i < end:
                x = round(w * (0.12 + (i - begin) / (end - begin) * 0.60))
                y = round(h * 0.62)
                bw, bh = round(w * 0.15), round(h * 0.18)
                color = (base + 3,) * 3 if scene == "low_contrast" else (138, 162, 180)
                if scene in {"box", "low_contrast", "partial_occlusion", "lookalike_panel"}:
                    cv2.rectangle(frame, (x, y), (x + bw, y + bh), color, -1)
                    if scene == "partial_occlusion" and i > begin + 10:
                        cv2.rectangle(frame, (x, y), (x + bw - 10, y + bh), (base,) * 3, -1)
                elif scene == "round_object":
                    cv2.circle(frame, (x + bw // 2, y + bh // 2), bh // 2, color, -1)
                elif scene == "rotated_box":
                    points = cv2.boxPoints(((x + bw / 2, y + bh / 2), (bw, bh), 42))
                    cv2.fillConvexPoly(frame, points.astype(np.int32), color)
            writer.write(frame)
    finally:
        writer.release()
    return CandidateWindow(begin / FPS, end / FPS) if scene in POSITIVES else None


def overlap(a: CandidateWindow, b: CandidateWindow) -> float:
    intersection = max(0.0, min(a.end_s, b.end_s) - max(a.start_s, b.start_s))
    return intersection / (max(a.end_s, b.end_s) - min(a.start_s, b.start_s))


def main() -> None:
    cv2.setNumThreads(1)
    breakdown = {}
    latency_ms = []
    seconds_video = seconds_cpu = 0.0
    with tempfile.TemporaryDirectory(prefix="siona-benchmark-") as tmp:
        path = Path(tmp) / "scene.avi"
        for scene in SCENES:
            tp = fp = fn = 0
            for seed in range(401, 407):
                expected = make_video(path, scene, seed)
                result = scan_video(path)
                hit = expected is not None and any(
                    overlap(found, expected) >= 0.3 for found in result.windows
                )
                tp += int(hit)
                fp += len(result.windows) - int(hit)
                fn += int(expected is not None and not hit)
                latency_ms.append(result.elapsed_seconds * 1000)
                seconds_video += result.source_seconds
                seconds_cpu += result.elapsed_seconds
            breakdown[scene] = {"tp": tp, "fp": fp, "fn": fn}
        make_video(path, "box", 700, w=1280, h=720, n=60 * FPS)
        stress = scan_video(path)
    tp_total = sum(v["tp"] for v in breakdown.values())
    fp_total = sum(v["fp"] for v in breakdown.values())
    fn_total = sum(v["fn"] for v in breakdown.values())
    print(
        json.dumps(
            {
                "material": "synthetic only",
                "clips": len(latency_ms),
                "seconds_video": seconds_video,
                "median_scan_ms": round(statistics.median(latency_ms), 1),
                "p95_scan_ms": round(
                    statistics.quantiles(latency_ms, n=20, method="inclusive")[18], 1
                ),
                "video_seconds_per_wall_second": round(seconds_video / seconds_cpu, 1),
                "precision": round(tp_total / max(1, tp_total + fp_total), 3),
                "recall": round(tp_total / max(1, tp_total + fn_total), 3),
                "tp": tp_total,
                "fp": fp_total,
                "fn": fn_total,
                "breakdown": breakdown,
                "stress_720p": {
                    "source_seconds": stress.source_seconds,
                    "seconds_to_scan": round(stress.elapsed_seconds, 3),
                    "frames_decoded": stress.decoded_frames,
                },
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
