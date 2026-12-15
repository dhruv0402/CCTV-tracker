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
