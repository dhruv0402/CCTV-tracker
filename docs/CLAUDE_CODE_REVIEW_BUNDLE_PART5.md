# Siona Trace — Code Review Bundle (Part 5) + Vertical Slice Results

## Vertical Slice ()

- Video:  (OpenCV , 398 sampled frames at 5 fps)

- Models:  (SCRFD) +  (ArcFace 112x112 aligned)

- Result: , , , 


## `src/siona_trace/store/sightings.py`
```python
"""Sighting store interface and in-memory implementation."""

from abc import ABC, abstractmethod
from datetime import datetime
from uuid import UUID

from siona_trace.core.schemas import SightingEvent, VerificationState


class SightingStore(ABC):
    """Persistence interface for SightingEvents."""

    @abstractmethod
    def save(self, sighting: SightingEvent) -> None:
        """Persist a sighting event (insert if absent; never overwrite human verdict)."""

    @abstractmethod
    def get(self, sighting_id: str) -> SightingEvent | None:
        """Fetch a sighting by ID."""

    @abstractmethod
    def list_by_person(self, person_id: UUID) -> list[SightingEvent]:
        """List sightings for a candidate person."""

    @abstractmethod
    def list_all(self, limit: int = 500) -> list[SightingEvent]:
        """List recent sightings."""

    @abstractmethod
    def list_window(
        self,
        *,
        site_id: str,
        window_start: datetime,
        window_end: datetime,
        person_id: UUID | None = None,
        zone_id: str | None = None,
    ) -> list[SightingEvent]:
        """List sightings within a site and time window."""

    @abstractmethod
    def update_review(
        self,
        sighting_id: str,
        *,
        verification_state: VerificationState,
        person_id: UUID | None,
    ) -> None:
        """Update human verification state and person_id."""

    @abstractmethod
    def delete_before(self, cutoff: datetime, *, exclude_ids: set[str] | None = None) -> int:
        """Delete sightings older than cutoff (excluding held evidence IDs)."""


class InMemorySightingStore(SightingStore):
    """In-memory sighting store for unit tests and CPU simulation."""

    def __init__(self) -> None:
        self._items: dict[str, SightingEvent] = {}

    def save(self, sighting: SightingEvent) -> None:
        if sighting.sighting_id not in self._items:
            self._items[sighting.sighting_id] = sighting

    def get(self, sighting_id: str) -> SightingEvent | None:
        return self._items.get(sighting_id)

    def list_by_person(self, person_id: UUID) -> list[SightingEvent]:
        return [s for s in self._items.values() if s.person_id == person_id]

    def list_all(self, limit: int = 500) -> list[SightingEvent]:
        return list(self._items.values())[:limit]

    def list_window(
        self,
        *,
        site_id: str,
        window_start: datetime,
        window_end: datetime,
        person_id: UUID | None = None,
        zone_id: str | None = None,
    ) -> list[SightingEvent]:
        out: list[SightingEvent] = []
        for s in self._items.values():
            if s.site_id != site_id or not (window_start <= s.ts_start <= window_end):
                continue
            if person_id is not None and s.person_id != person_id:
                continue
            if zone_id is not None and s.zone_id != zone_id:
                continue
            out.append(s)
        return sorted(out, key=lambda s: s.ts_start)

    def update_review(
        self,
        sighting_id: str,
        *,
        verification_state: VerificationState,
        person_id: UUID | None,
    ) -> None:
        s = self._items.get(sighting_id)
        if s is not None:
            self._items[sighting_id] = s.model_copy(
                update={"verification_state": verification_state, "person_id": person_id}
            )

    def delete_before(self, cutoff: datetime, *, exclude_ids: set[str] | None = None) -> int:
        held = exclude_ids or set()
        expired = [
            sid
            for sid, s in self._items.items()
            if s.ts_end < cutoff and sid not in held
        ]
        for sid in expired:
            del self._items[sid]
        return len(expired)

```

## `src/siona_trace/ingest/interfaces.py`
```python
"""Ingest interfaces for video frame sources."""

from abc import ABC, abstractmethod
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime

import numpy as np
from numpy.typing import NDArray


@dataclass(frozen=True)
class SampledFrame:
    """A single sampled video frame."""

    frame_id: str
    camera_id: str
    site_id: str
    zone_id: str
    ts: datetime
    image: NDArray[np.uint8]


class FrameSource(ABC):
    """Interface for camera/video frame sources."""

    @abstractmethod
    def open(self) -> None:
        """Open the underlying stream or file."""

    @abstractmethod
    def read_frames(self, sample_fps: float = 5.0) -> Iterator[SampledFrame]:
        """Yield sampled frames at up to sample_fps."""

    @abstractmethod
    def close(self) -> None:
        """Release resources."""

    @property
    @abstractmethod
    def status(self) -> str:
        """Return health status (OK, DEGRADED, CLOCK_SUSPECT, CLOSED)."""

```

## `src/siona_trace/core/logging.py`
```python
"""Structured JSON logging with PII and biometric data scrubber."""

import logging
import sys
from collections.abc import MutableMapping
from typing import Any

import structlog

# Keys that must never appear in logs (personal data, embeddings, image bytes, free-text reasons)
REDACTED_KEYS = frozenset(
    {
        "full_name",
        "name",
        "employee_name",
        "embedding",
        "embeddings",
        "face_embedding",
        "body_embedding",
        "image",
        "images",
        "image_bytes",
        "frame_bytes",
        "crop_bytes",
        "password",
        "password_hash",
        "totp_secret",
        "totp_secret_enc",
        "reason",
        "note",
        "reasoning",
        "jwt",
        "token",
    }
)


def scrub_pii(
    _logger: Any, _method_name: str, event_dict: MutableMapping[str, Any]
) -> MutableMapping[str, Any]:
    """Redact sensitive keys and raw bytes from log events."""
    for key in list(event_dict.keys()):
        if key.lower() in REDACTED_KEYS:
            event_dict[key] = "[REDACTED]"
        elif isinstance(event_dict[key], (bytes, bytearray)):
            event_dict[key] = "[REDACTED_BYTES]"
    return event_dict


def configure_logging(level: str = "INFO") -> None:
    """Configure structlog for JSON output with PII scrubbing."""
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, level.upper(), logging.INFO),
    )
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            scrub_pii,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, level.upper(), logging.INFO)
        ),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """Return a bound structlog logger."""
    return structlog.get_logger(name)  # type: ignore[no-any-return]

```

## `src/siona_trace/services/health.py`
```python
"""Camera health, readiness score, and clock-skew detection."""

from dataclasses import dataclass


@dataclass
class CameraHealth:
    camera_id: str
    fps: float
    lag_s: float
    drops: int
    clock_skew_s: float
    total_tracklets: int
    usable_tracklets: int

    @property
    def readiness_score(self) -> float:
        if self.total_tracklets == 0:
            return 0.0
        return round(self.usable_tracklets / self.total_tracklets, 4)

    @property
    def status(self) -> str:
        if abs(self.clock_skew_s) > 5.0:
            return "CLOCK_SUSPECT"
        if self.lag_s > 5.0 or self.fps < 1.0:
            return "DEGRADED"
        return "OK"

```

## `tests/unit/test_identity.py`
```python
"""Unit tests for Matcher, door-event fusion, SightingStore, and calibration."""

from datetime import timedelta
from uuid import uuid4

import numpy as np

from siona_trace.core.ids import new_id
from siona_trace.core.schemas import DoorEvent, Tracklet, TrackletFace
from siona_trace.core.time import now_utc
from siona_trace.eval.calibrate import calibrate_thresholds
from siona_trace.identity.door_fusion import fuse_door_events
from siona_trace.identity.gallery import GalleryTemplate, InMemoryGallery
from siona_trace.identity.matcher import Matcher, Thresholds
from siona_trace.store.sightings import InMemorySightingStore


def _unit_vec(idx: int, dim: int = 512) -> np.ndarray:
    v = np.zeros(dim, dtype=np.float32)
    v[idx] = 1.0
    return v


def test_matcher_high_review_unknown_and_unusable() -> None:
    gallery = InMemoryGallery()
    p1, p2 = uuid4(), uuid4()
    gallery.add_template(GalleryTemplate(uuid4(), p1, _unit_vec(0), "face-dev-0", 0.9))
    gallery.add_template(GalleryTemplate(uuid4(), p2, _unit_vec(1), "face-dev-0", 0.9))

    matcher = Matcher(gallery)
    thresholds = Thresholds(t_high=0.70, t_low=0.50, margin=0.10)
    now = now_utc()

    # 1. HIGH_CANDIDATE
    trk_high = Tracklet(
        track_id=new_id("t"),
        camera_id="cam-01",
        ts_start=now,
        ts_end=now,
        faces=[TrackletFace(quality=0.9, embedding_ref="m1", crop_ref="c1")],
    )
    s_high = matcher.match_tracklet(
        trk_high, [_unit_vec(0)], site_id="plant-1", zone_id="z-1", thresholds=thresholds
    )
    assert s_high.machine_status == "HIGH_CANDIDATE"
    assert s_high.person_id == p1
    assert s_high.verification_state == "UNVERIFIED"

    # 2. REVIEW_CANDIDATE (two candidates within margin)
    ambiguous = (0.72 * _unit_vec(0) + 0.69 * _unit_vec(1)).astype(np.float32)
    ambiguous /= np.linalg.norm(ambiguous)
    s_rev = matcher.match_tracklet(
        trk_high, [ambiguous], site_id="plant-1", zone_id="z-1", thresholds=thresholds
    )
    assert s_rev.machine_status == "REVIEW_CANDIDATE"
    assert s_rev.verification_state == "UNVERIFIED"

    # 3. UNKNOWN
    s_unk = matcher.match_tracklet(
        trk_high, [_unit_vec(2)], site_id="plant-1", zone_id="z-1", thresholds=thresholds
    )
    assert s_unk.machine_status == "UNKNOWN"
    assert s_unk.person_id is None

    # 4. UNUSABLE_FACE
    trk_empty = Tracklet(
        track_id=new_id("t"), camera_id="cam-01", ts_start=now, ts_end=now, faces=[]
    )
    s_unu = matcher.match_tracklet(
        trk_empty, [], site_id="plant-1", zone_id="z-1", thresholds=thresholds
    )
    assert s_unu.machine_status == "UNUSABLE_FACE"


def test_door_fusion_agreement_and_conflict() -> None:
    gallery = InMemoryGallery()
    p1, p2 = uuid4(), uuid4()
    gallery.add_template(GalleryTemplate(uuid4(), p1, _unit_vec(0), "face-dev-0", 0.9))
    matcher = Matcher(gallery)
    now = now_utc()
    trk = Tracklet(
        track_id=new_id("t"),
        camera_id="cam-01",
        ts_start=now,
        ts_end=now,
        faces=[TrackletFace(quality=0.9, embedding_ref="m1", crop_ref="c1")],
    )
    sighting = matcher.match_tracklet(
        trk, [_unit_vec(0)], site_id="plant-1", zone_id="z-1", thresholds=Thresholds()
    )

    mapping = {"E-1": p1, "E-2": p2}
    agree = DoorEvent(
        door_id="d1",
        site_id="plant-1",
        employee_code="E-1",
        ts=now + timedelta(seconds=2),
        result="GRANTED",
    )
    fused_ok = fuse_door_events(sighting, [agree], mapping)
    assert "door_event" in fused_ok.evidence
    assert not fused_ok.flag_conflict

    conflict = DoorEvent(
        door_id="d1",
        site_id="plant-1",
        employee_code="E-2",
        ts=now - timedelta(seconds=2),
        result="GRANTED",
    )
    fused_bad = fuse_door_events(sighting, [conflict], mapping)
    assert fused_bad.flag_conflict

    # Swipe at a different door (d2) must NOT count as agreement for cam-01
    other_door = fuse_door_events(
        sighting,
        [agree],
        mapping,
        door_to_camera_ids={"d1": {"cam-other"}},
    )
    assert "door_event" not in other_door.evidence
    assert not other_door.flag_conflict


def test_sighting_store_and_calibration() -> None:
    store = InMemorySightingStore()
    assert store.get("missing") is None

    report = calibrate_thresholds(
        genuine_scores=[0.65, 0.75, 0.85, 0.90],
        impostor_scores=[0.10, 0.20, 0.30, 0.40],
        target_fmr=0.05,
    )
    assert report.thresholds.t_high >= report.thresholds.t_low

```
