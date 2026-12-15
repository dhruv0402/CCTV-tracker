# Siona Trace — Code Review Bundle (Part 3)

## `scripts/simulate.py`
```python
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

```

## `src/siona_trace/core/schemas.py`
```python
"""Pydantic v2 event and domain schemas per 04_DATA_AND_API_SPEC.md."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

MachineStatus = Literal["HIGH_CANDIDATE", "REVIEW_CANDIDATE", "UNKNOWN", "UNUSABLE_FACE"]
VerificationState = Literal["UNVERIFIED", "VERIFIED_BY_HUMAN", "REJECTED_BY_HUMAN"]


class FrameRef(BaseModel):
    """Reference to a sampled frame in shared memory or ring buffer."""

    frame_id: str
    camera_id: str
    site_id: str
    zone_id: str
    ts: datetime
    ring_ref: str


class TrackletFace(BaseModel):
    """Face observation within a tracklet."""

    quality: float = Field(ge=0.0, le=1.0)
    embedding_ref: str
    crop_ref: str


class Tracklet(BaseModel):
    """Closed per-camera person tracklet."""

    track_id: str
    camera_id: str
    ts_start: datetime
    ts_end: datetime
    faces: list[TrackletFace] = Field(default_factory=list)
    body_embedding_ref: str | None = None
    clip_ref: str | None = None


class SightingEvent(BaseModel):
    """Identity resolution output for a tracklet."""

    sighting_id: str
    site_id: str
    camera_id: str
    zone_id: str
    track_id: str
    ts_start: datetime
    ts_end: datetime
    person_id: UUID | None = None
    machine_status: MachineStatus
    match_score: float | None = None
    runner_up_score: float | None = None
    face_quality: float | None = None
    evidence: list[str] = Field(default_factory=list)
    flag_conflict: bool = False
    verification_state: VerificationState = "UNVERIFIED"
    thumbnail_ref: str | None = None
    clip_ref: str | None = None
    model_version: str
    settings_version: int


class DoorEvent(BaseModel):
    """Access-control door reader event."""

    door_id: str
    site_id: str
    employee_code: str
    ts: datetime
    result: Literal["GRANTED", "DENIED"]


class Alert(BaseModel):
    """Restricted-zone or system alert (candidate wording only)."""

    alert_id: str
    site_id: str
    zone_id: str
    sighting_id: str
    person_id: UUID | None = None
    match_score: float | None = None
    message: str
    ts: datetime


class HealthHeartbeat(BaseModel):
    """Component health heartbeat."""

    component: str
    site_id: str
    status: Literal["OK", "DEGRADED", "DOWN", "CLOCK_SUSPECT"]
    ts: datetime
    detail: dict[str, str | float | int] = Field(default_factory=dict)

```

## `src/siona_trace/perception/interfaces.py`
```python
"""Perception interfaces so every AI component can be swapped."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

import numpy as np
from numpy.typing import NDArray


@dataclass(frozen=True)
class DetectedFace:
    """Bounding box and confidence for a detected face."""

    bbox: tuple[float, float, float, float]  # x1, y1, x2, y2
    confidence: float
    landmarks: tuple[tuple[float, float], ...] = ()


@dataclass(frozen=True)
class QualityResult:
    """Face quality assessment result."""

    score: float
    is_usable: bool
    reasons: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class TrackState:
    """Active per-camera track."""

    track_id: str
    bbox: tuple[float, float, float, float]
    confidence: float
    age: int = 1


class FaceDetector(ABC):
    @abstractmethod
    def detect(self, image: NDArray[np.uint8]) -> list[DetectedFace]:
        """Detect faces in a BGR image."""


class FaceQuality(ABC):
    @abstractmethod
    def assess(
        self, image: NDArray[np.uint8], face: DetectedFace, min_quality: float = 0.4
    ) -> QualityResult:
        """Score face quality in [0, 1] and check against min_quality."""


class FaceEmbedder(ABC):
    @abstractmethod
    def embed(self, face_crop: NDArray[np.uint8]) -> NDArray[np.float32]:
        """Return L2-normalised 512-d embedding."""


class Tracker(ABC):
    @abstractmethod
    def update(self, detections: list[DetectedFace]) -> list[TrackState]:
        """Update tracker with current frame detections and return active tracks."""

    @abstractmethod
    def pop_closed_tracks(self) -> list[str]:
        """Return track_ids that have closed since the last call."""


class BodyEmbedder(ABC):
    @abstractmethod
    def embed(self, body_crop: NDArray[np.uint8]) -> NDArray[np.float32]:
        """Return L2-normalised body re-ID embedding."""


class LivenessChecker(ABC):
    @abstractmethod
    def check(self, face_crop: NDArray[np.uint8]) -> tuple[bool, float]:
        """Return (is_live, score) for passive liveness."""

```

## `tests/e2e/test_incidents.py`
```python
"""E2E incident tests (INC-001 to INC-005) using sim/output/."""

from pathlib import Path

import pyotp
import pytest
from fastapi.testclient import TestClient
from scripts.replay_mock import replay_to_store
from scripts.seed_from_sim import load_sim_world

from siona_trace.api.app import create_app


def test_incidents_e2e_replay_and_invariants(monkeypatch: pytest.MonkeyPatch) -> None:
    sim_dir = Path("sim/output")
    world = load_sim_world(sim_dir)
    app = create_app()
    svc = app.state.services

    # 1. ENV=production must refuse mock replay
    monkeypatch.setenv("ENV", "production")
    with pytest.raises(RuntimeError):
        replay_to_store(sim_dir, svc.store, world)
    monkeypatch.delenv("ENV", raising=False)

    # 2. Replay day
    stored, dropped = replay_to_store(sim_dir, svc.store, world, instant=True)
    assert stored > 0
    assert dropped >= 0  # INC-003: excluded-zone camera sightings never stored

    # 3. API health reports simulated_data=True
    client = TestClient(app)
    h = client.get("/v1/health")
    assert h.status_code == 200
    assert h.json()["simulated_data"] is True

    # 4. INC-003: zero stored sightings in excluded zones
    all_sightings = svc.store.list_all(limit=5000)
    for s in all_sightings:
        assert s.zone_id not in world.excluded_zones
        assert s.model_version == "mock-0"
        # INC-005: never auto-verified
        assert s.verification_state == "UNVERIFIED"

    # 5. INC-004: any sighting with UNKNOWN has no person_id
    unknowns = [s for s in all_sightings if s.machine_status == "UNKNOWN"]
    assert len(unknowns) > 0
    assert all(u.person_id is None for u in unknowns)

    # 6. Operator reviews a sighting via API
    op_sec = pyotp.random_base32()
    svc.auth.register_user(
        username="op1", password="pw-long-enough", role="OPERATOR", totp_secret=op_sec
    )
    op_tok = svc.auth.authenticate("op1", "pw-long-enough", pyotp.TOTP(op_sec).now())
    q = client.get("/v1/review/queue", headers={"Authorization": f"Bearer {op_tok}"})
    assert q.status_code == 200
    assert len(q.json()["items"]) > 0

```

## `infra/docker-compose.yml`
```yaml
services:
  postgres:
    image: pgvector/pgvector:pg16
    container_name: siona-postgres
    environment:
      POSTGRES_USER: ${POSTGRES_USER:-siona}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-siona_dev_pw}
      POSTGRES_DB: ${POSTGRES_DB:-siona_trace}
    ports:
      - "5433:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER:-siona} -d ${POSTGRES_DB:-siona_trace}"]
      interval: 5s
      timeout: 5s
      retries: 10

  nats:
    image: nats:2.10-alpine
    container_name: siona-nats
    command: ["--jetstream", "--store_dir=/data", "-m", "8222"]
    ports:
      - "4222:4222"
      - "8222:8222"
    volumes:
      - natsdata:/data
    healthcheck:
      test: ["CMD-SHELL", "wget -qO- http://localhost:8222/healthz || exit 1"]
      interval: 5s
      timeout: 5s
      retries: 10

  minio:
    image: minio/minio:RELEASE.2024-03-26T22-10-45Z
    container_name: siona-minio
    command: server /data --console-address ":9001"
    environment:
      MINIO_ROOT_USER: ${MINIO_ACCESS_KEY:-minioadmin}
      MINIO_ROOT_PASSWORD: ${MINIO_SECRET_KEY:-minioadmin_dev}
    ports:
      - "9000:9000"
      - "9001:9001"
    volumes:
      - miniodata:/data
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:9000/minio/health/live"]
      interval: 5s
      timeout: 5s
      retries: 10

  prometheus:
    image: prom/prometheus:v2.51.2
    container_name: siona-prometheus
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml:ro
    ports:
      - "9090:9090"

  keycloak:
    image: quay.io/keycloak/keycloak:24.0
    container_name: siona-keycloak
    profiles: ["keycloak"]
    command: start-dev
    environment:
      KEYCLOAK_ADMIN: admin
      KEYCLOAK_ADMIN_PASSWORD: admin_dev_only
    ports:
      - "8080:8080"

volumes:
  pgdata:
  natsdata:
  miniodata:

```

## `src/siona_trace/eval/calibrate.py`
```python
"""Threshold calibration from genuine and impostor score distributions."""

from dataclasses import dataclass

import numpy as np

from siona_trace.identity.matcher import Thresholds


@dataclass(frozen=True)
class CalibrationReport:
    thresholds: Thresholds
    target_fmr: float
    measured_fmr: float
    measured_tmr: float


def calibrate_thresholds(
    genuine_scores: list[float],
    impostor_scores: list[float],
    *,
    target_fmr: float = 1e-3,
    review_quantile: float = 0.05,
    margin: float = 0.10,
) -> CalibrationReport:
    """Derive t_high from target FMR on impostor_scores and t_low from genuine_scores."""
    if not genuine_scores or not impostor_scores:
        raise ValueError("Both genuine_scores and impostor_scores must be non-empty.")

    imp = np.array(impostor_scores, dtype=np.float64)
    gen = np.array(genuine_scores, dtype=np.float64)

    t_high = float(np.quantile(imp, 1.0 - target_fmr))
    t_low = min(t_high - 0.05, float(np.quantile(gen, review_quantile)))
    t_low = max(0.0, t_low)

    measured_fmr = float(np.mean(imp >= t_high))
    measured_tmr = float(np.mean(gen >= t_high))

    return CalibrationReport(
        thresholds=Thresholds(
            t_high=round(t_high, 4),
            t_low=round(t_low, 4),
            margin=margin,
        ),
        target_fmr=target_fmr,
        measured_fmr=round(measured_fmr, 6),
        measured_tmr=round(measured_tmr, 4),
    )


def split_calibrate_and_eval(
    cal_genuine: list[float],
    cal_impostor: list[float],
    eval_genuine: list[float],
    eval_impostor: list[float],
    *,
    target_fmr: float = 1e-2,
) -> tuple[CalibrationReport, float, float]:
    """Calibrate thresholds on split A (cal_*), then measure FMR/TMR on split B (eval_*)."""
    cal_report = calibrate_thresholds(cal_genuine, cal_impostor, target_fmr=target_fmr)
    t_high = cal_report.thresholds.t_high
    eval_fmr = float(np.mean(np.array(eval_impostor) >= t_high))
    eval_tmr = float(np.mean(np.array(eval_genuine) >= t_high))
    return cal_report, round(eval_fmr, 6), round(eval_tmr, 4)

```
