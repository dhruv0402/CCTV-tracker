"""Integration test for scripts/simulate.py with 2 virtual cameras (1 normal, 1 excluded)."""

from pathlib import Path

import cv2
import numpy as np
import yaml
from scripts.simulate import run_simulation


def _write_synthetic_video(path: Path, frames: int = 10) -> None:
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 10.0, (320, 240))
    rng = np.random.default_rng(7)
    for _ in range(frames):
        frame = rng.integers(60, 200, size=(240, 320, 3), dtype=np.uint8)
        writer.write(frame)
    writer.release()


def test_two_camera_simulation_respects_zone_exclusion(tmp_path: Path) -> None:
    v1 = tmp_path / "cam1.mp4"
    v2 = tmp_path / "cam2.mp4"
    _write_synthetic_video(v1)
    _write_synthetic_video(v2)

    cfg = {
        "site": {"site_id": "plant-1"},
        "zones": [
            {"zone_id": "z-entrance", "recognition_enabled": True},
            {"zone_id": "z-restroom", "recognition_enabled": False},
        ],
        "cameras": [
            {
                "camera_id": "cam-01",
                "zone_id": "z-entrance",
                "source_ref": str(v1),
                "sample_fps": 5,
            },
            {
                "camera_id": "cam-02",
                "zone_id": "z-restroom",
                "source_ref": str(v2),
                "sample_fps": 5,
            },
        ],
    }
    cfg_path = tmp_path / "sim.yml"
    cfg_path.write_text(yaml.safe_dump(cfg), encoding="utf-8")

    tracklets, fps = run_simulation(cfg_path)
    assert fps > 0
    assert len(tracklets) >= 1
    assert all(t.camera_id == "cam-01" for t in tracklets)
    assert not any(t.camera_id == "cam-02" for t in tracklets)


def test_run_pipeline_end_to_end_matches_and_stores(tmp_path: Path) -> None:
    from siona_trace.identity.gallery import InMemoryGallery
    from siona_trace.identity.matcher import Matcher
    from siona_trace.ingest.sources import FileFrameSource
    from siona_trace.perception.onnx_adapters import MockFaceDetector, MockFaceEmbedder
    from siona_trace.perception.quality import DefaultFaceQuality
    from siona_trace.perception.tracker import IoUTracker
    from siona_trace.store.sightings import InMemorySightingStore
    from siona_trace.workers.pipeline import run_pipeline

    v1 = tmp_path / "cam1.mp4"
    _write_synthetic_video(v1)
    store = InMemorySightingStore()
    sightings = run_pipeline(
        source=FileFrameSource(str(v1), "cam-01", "plant-1", "z-entrance"),
        site_id="plant-1",
        camera_id="cam-01",
        zone_id="z-entrance",
        excluded_zones={"z-restroom"},
        detector=MockFaceDetector(),
        quality_gate=DefaultFaceQuality(min_face_px=20, blur_threshold=10.0),
        embedder=MockFaceEmbedder(),
        tracker=IoUTracker(),
        matcher=Matcher(InMemoryGallery()),
        store=store,
    )
    assert len(sightings) >= 1
    assert store.get(sightings[0].sighting_id) is not None
    assert sightings[0].verification_state == "UNVERIFIED"
