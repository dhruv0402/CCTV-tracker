"""Simulate virtual cameras from video files through the perception pipeline."""

import argparse
import time
import urllib.request
from pathlib import Path

import yaml

from siona_trace.core.ids import new_id
from siona_trace.core.logging import configure_logging, get_logger
from siona_trace.core.schemas import SightingEvent, Tracklet, TrackletFace
from siona_trace.ingest.sources import FileFrameSource
from siona_trace.ingest.zone_filter import filter_excluded_zones
from siona_trace.perception.onnx_adapters import MockFaceDetector, MockFaceEmbedder
from siona_trace.perception.quality import DefaultFaceQuality
from siona_trace.perception.tracker import IoUTracker
from siona_trace.perception.tracklet import TrackletBuilder

logger = get_logger(__name__)


def run_simulation(config_path: Path) -> tuple[list[Tracklet], float]:
    """Run perception simulation from a site YAML config. Returns (tracklets, fps)."""
    cfg = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    site_id = cfg["site"]["site_id"]
    excluded_zones = {
        z["zone_id"] for z in cfg.get("zones", []) if not z.get("recognition_enabled", True)
    }

    detector = MockFaceDetector()
    quality_gate = DefaultFaceQuality()
    embedder = MockFaceEmbedder()

    all_tracklets: list[Tracklet] = []
    frames_processed = 0
    t0 = time.perf_counter()

    for cam in cfg.get("cameras", []):
        source = FileFrameSource(
            path=cam["source_ref"],
            camera_id=cam["camera_id"],
            site_id=site_id,
            zone_id=cam["zone_id"],
        )
        tracker = IoUTracker()
        builder = TrackletBuilder(top_k=5)
        try:
            source.open()
            frames = filter_excluded_zones(
                source.read_frames(sample_fps=float(cam.get("sample_fps", 5.0))),
                excluded_zones,
            )
            for frame in frames:
                frames_processed += 1
                dets = detector.detect(frame.image)
                tracks = tracker.update(dets)
                for trk in tracks:
                    x1, y1, x2, y2 = (int(v) for v in trk.bbox)
                    crop = frame.image[max(0, y1) : max(1, y2), max(0, x1) : max(1, x2)]
                    q = quality_gate.assess(
                        frame.image,
                        next((d for d in dets if d.bbox == trk.bbox), dets[0]),
                    )
                    face_obs: TrackletFace | None = None
                    if q.is_usable and crop.size > 0:
                        _ = embedder.embed(crop)
                        face_obs = TrackletFace(
                            quality=q.score,
                            embedding_ref=new_id("mem"),
                            crop_ref=new_id("obj"),
                        )
                    builder.add_observation(trk.track_id, cam["camera_id"], frame.ts, face_obs)
                for closed_id in tracker.pop_closed_tracks():
                    t = builder.close_tracklet(closed_id)
                    if t is not None:
                        all_tracklets.append(t)
        finally:
            source.close()

        all_tracklets.extend(builder.flush_all())

    elapsed = max(1e-6, time.perf_counter() - t0)
    fps = frames_processed / elapsed
    logger.info(
        "simulation_complete",
        site_id=site_id,
        frames_processed=frames_processed,
        tracklets=len(all_tracklets),
        cpu_fps=round(fps, 2),
    )
    return all_tracklets, fps


def main() -> None:
    configure_logging()
    parser = argparse.ArgumentParser(description="Run Siona Trace virtual camera simulation.")
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("infra/config.example.yml"),
        help="Path to site YAML config",
    )
    parser.add_argument(
        "--api-url",
        type=str,
        default=None,
        help="Optional API base URL (e.g. http://127.0.0.1:8000) to push sightings",
    )
    args = parser.parse_args()
    tracklets, fps = run_simulation(args.config)
    if args.api_url:
        for t in tracklets:
            s = SightingEvent(
                sighting_id=new_id("s"),
                site_id="plant-1",
                camera_id=t.camera_id,
                zone_id="z-entrance",
                track_id=t.track_id,
                ts_start=t.ts_start,
                ts_end=t.ts_end,
                person_id=None,
                machine_status="UNKNOWN" if t.faces else "UNUSABLE_FACE",
                face_quality=max((f.quality for f in t.faces), default=None),
                evidence=["face"] if t.faces else [],
                verification_state="UNVERIFIED",
                model_version="face-dev-0",
                settings_version=1,
            )
            req = urllib.request.Request(
                f"{args.api_url.rstrip('/')}/v1/internal/sightings",
                data=s.model_dump_json().encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            urllib.request.urlopen(req, timeout=5)
        print(f"Pushed {len(tracklets)} sightings to {args.api_url}")
    print(f"Simulation complete: {len(tracklets)} tracklets, {fps:.2f} FPS (CPU)")


if __name__ == "__main__":
    main()
