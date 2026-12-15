# Siona Trace — Code Review Bundle (Part 4)

## `scripts/replay_mock.py`
```python
"""Replay mock_sightings.jsonl and door_events.jsonl into Siona Trace."""

import argparse
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

from scripts.seed_from_sim import SeededWorld, load_sim_world

from siona_trace.core.schemas import DoorEvent, SightingEvent
from siona_trace.identity.door_fusion import fuse_door_events
from siona_trace.store.sightings import InMemorySightingStore


def replay_to_store(
    sim_dir: Path,
    store: InMemorySightingStore,
    world: SeededWorld,
    *,
    speed: float = 0.0,
    instant: bool = True,
) -> tuple[int, int]:
    """Replay mock_sightings.jsonl and door_events.jsonl. Returns (stored, dropped_excluded)."""
    if os.environ.get("ENV") == "production":
        raise RuntimeError("Refusing to run mock replay when ENV=production.")

    door_events: list[DoorEvent] = []
    door_path = sim_dir / "door_events.jsonl"
    if door_path.exists():
        for line in door_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            raw = json.loads(line)
            door_events.append(
                DoorEvent(
                    door_id=raw["door_id"],
                    site_id=raw.get("site_id", world.site_id),
                    employee_code=raw["employee_code"],
                    ts=datetime.fromisoformat(raw["ts"]),
                    result=raw["result"],
                )
            )

    stored = 0
    dropped = 0
    for line in (sim_dir / "mock_sightings.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        raw = json.loads(line)
        if raw["zone_id"] in world.excluded_zones:
            dropped += 1
            continue

        emp_code = raw.get("person_id") or raw.get("employee_code")
        pid = world.employee_code_to_pid.get(emp_code) if emp_code else None
        status = raw.get("machine_status", "UNKNOWN")
        if pid is None and status in ("HIGH_CANDIDATE", "REVIEW_CANDIDATE"):
            status = "UNKNOWN"

        sighting = SightingEvent(
            sighting_id=raw["sighting_id"],
            site_id=raw.get("site_id", world.site_id),
            camera_id=raw["camera_id"],
            zone_id=raw["zone_id"],
            track_id=raw["track_id"],
            ts_start=datetime.fromisoformat(raw["ts_start"]),
            ts_end=datetime.fromisoformat(raw["ts_end"]),
            person_id=pid,
            machine_status=status,
            match_score=raw.get("match_score"),
            runner_up_score=raw.get("runner_up_score"),
            face_quality=raw.get("face_quality"),
            evidence=raw.get("evidence", ["face"]),
            flag_conflict=raw.get("flag_conflict", False),
            verification_state="UNVERIFIED",
            model_version="mock-0",
            settings_version=1,
        )
        sighting = fuse_door_events(sighting, door_events, world.employee_code_to_pid)
        store.save(sighting)
        stored += 1
        if not instant and speed > 0:
            time.sleep(0.001 / speed)

    return stored, dropped


def main() -> None:
    if os.environ.get("ENV") == "production":
        print("ERROR: Refusing to run mock replay when ENV=production.", file=sys.stderr)
        sys.exit(1)

    parser = argparse.ArgumentParser(description="Replay mock sightings and door events.")
    parser.add_argument("--sim-dir", type=Path, default=Path("sim/output"))
    parser.add_argument("--speed", type=float, default=100.0)
    parser.add_argument("--instant", action="store_true", default=True)
    args = parser.parse_args()

    world = load_sim_world(args.sim_dir)
    store = InMemorySightingStore()
    stored, dropped = replay_to_store(
        args.sim_dir, store, world, speed=args.speed, instant=args.instant
    )
    print(
        f"Replayed {stored} sightings (dropped {dropped} in excluded zones), model_version=mock-0"
    )


if __name__ == "__main__":
    main()

```

## `scripts/seed_from_sim.py`
```python
"""Seed Siona Trace state from sim/output/ (layout, employees, visitors)."""

import argparse
import csv
import json
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID, uuid5

SIM_NAMESPACE = UUID("12345678-1234-5678-1234-567812345678")


def sim_uuid(key: str) -> UUID:
    """Deterministic UUID for a simulation ID."""
    return uuid5(SIM_NAMESPACE, key)


@dataclass
class SeededWorld:
    site_id: str
    excluded_zones: set[str]
    employee_code_to_pid: dict[str, UUID]
    visitor_codes: set[str]


def load_sim_world(sim_dir: Path = Path("sim/output")) -> SeededWorld:
    layout = json.loads((sim_dir / "factory_layout.json").read_text(encoding="utf-8"))
    site_id = layout.get("site_id", "plant-1")
    excluded_zones = {
        z["zone_id"] for z in layout.get("zones", []) if not z.get("recognition_enabled", True)
    }

    emp_map: dict[str, UUID] = {}
    with (sim_dir / "employees.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            code = row["employee_code"]
            emp_map[code] = sim_uuid(code)

    vis_codes: set[str] = set()
    with (sim_dir / "visitors.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            vis_codes.add(row.get("visitor_id") or row.get("employee_code", ""))

    return SeededWorld(
        site_id=site_id,
        excluded_zones=excluded_zones,
        employee_code_to_pid=emp_map,
        visitor_codes=vis_codes,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed Siona Trace from sim/output/")
    parser.add_argument("--sim-dir", type=Path, default=Path("sim/output"))
    args = parser.parse_args()
    world = load_sim_world(args.sim_dir)
    print(
        f"Seeded site={world.site_id}: {len(world.employee_code_to_pid)} employees "
        f"(consent=SIMULATED), {len(world.visitor_codes)} visitors (unenrolled), "
        f"{len(world.excluded_zones)} excluded zones."
    )


if __name__ == "__main__":
    main()

```

## `src/siona_trace/ingest/sources.py`
```python
"""File and RTSP FrameSource implementations."""

import time
from collections import deque
from collections.abc import Iterator
from datetime import timedelta

import cv2
import numpy as np

from siona_trace.core.ids import new_id
from siona_trace.core.logging import get_logger
from siona_trace.core.time import now_utc
from siona_trace.ingest.interfaces import FrameSource, SampledFrame

logger = get_logger(__name__)


class FileFrameSource(FrameSource):
    """Read frames from a local video file (dev/simulation mode)."""

    def __init__(
        self,
        path: str,
        camera_id: str,
        site_id: str,
        zone_id: str,
    ) -> None:
        self._path = path
        self._camera_id = camera_id
        self._site_id = site_id
        self._zone_id = zone_id
        self._cap: cv2.VideoCapture | None = None
        self._status = "CLOSED"

    def open(self) -> None:
        self._cap = cv2.VideoCapture(self._path)
        if not self._cap.isOpened():
            self._status = "DEGRADED"
            raise RuntimeError(f"Failed to open video file: {self._path}")
        self._status = "OK"

    def read_frames(self, sample_fps: float = 5.0) -> Iterator[SampledFrame]:
        if self._cap is None or not self._cap.isOpened():
            self.open()
        assert self._cap is not None

        native_fps = self._cap.get(cv2.CAP_PROP_FPS) or 25.0
        step = max(1, int(round(native_fps / sample_fps)))
        idx = 0
        base_ts = now_utc()

        while True:
            ok, frame = self._cap.read()
            if not ok:
                break
            if idx % step == 0:
                ts = base_ts + timedelta(seconds=idx / native_fps)
                yield SampledFrame(
                    frame_id=new_id("frm"),
                    camera_id=self._camera_id,
                    site_id=self._site_id,
                    zone_id=self._zone_id,
                    ts=ts,
                    image=frame.astype(np.uint8),
                )
            idx += 1

    def close(self) -> None:
        if self._cap is not None:
            self._cap.release()
            self._cap = None
        self._status = "CLOSED"

    @property
    def status(self) -> str:
        return self._status


class RtspFrameSource(FrameSource):
    """RTSP stream source with exponential backoff (1s-60s) and drop-oldest backpressure."""

    def __init__(
        self,
        rtsp_url: str,
        camera_id: str,
        site_id: str,
        zone_id: str,
        *,
        max_queue_size: int = 30,
        max_clock_skew_s: float = 5.0,
    ) -> None:
        self._url = rtsp_url
        self._camera_id = camera_id
        self._site_id = site_id
        self._zone_id = zone_id
        self._max_queue_size = max_queue_size
        self._max_clock_skew_s = max_clock_skew_s
        self._cap: cv2.VideoCapture | None = None
        self._status = "CLOSED"
        self._buffer: deque[SampledFrame] = deque(maxlen=max_queue_size)
        self.frames_dropped_total = 0

    def open(self) -> None:
        backoff = 1.0
        while True:
            cap = cv2.VideoCapture(self._url)
            if cap.isOpened():
                self._cap = cap
                self._status = "OK"
                return
            self._status = "DEGRADED"
            logger.warning("rtsp_reconnect", camera_id=self._camera_id, backoff_s=backoff)
            time.sleep(backoff)
            backoff = min(60.0, backoff * 2.0)

    def read_frames(self, sample_fps: float = 5.0) -> Iterator[SampledFrame]:
        if self._cap is None or not self._cap.isOpened():
            self.open()
        assert self._cap is not None

        interval = 1.0 / max(0.1, sample_fps)
        last_sample = 0.0

        while True:
            ok, frame = self._cap.read()
            if not ok:
                self._status = "DEGRADED"
                self.close()
                self.open()
                continue

            now_mono = time.monotonic()
            if now_mono - last_sample < interval:
                continue
            last_sample = now_mono

            if len(self._buffer) == self._max_queue_size:
                self.frames_dropped_total += 1
            sampled = SampledFrame(
                frame_id=new_id("frm"),
                camera_id=self._camera_id,
                site_id=self._site_id,
                zone_id=self._zone_id,
                ts=now_utc(),
                image=frame.astype(np.uint8),
            )
            self._buffer.append(sampled)
            yield self._buffer.popleft()

    def close(self) -> None:
        if self._cap is not None:
            self._cap.release()
            self._cap = None
        self._status = "CLOSED"

    @property
    def status(self) -> str:
        return self._status

```
