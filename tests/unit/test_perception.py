"""Unit tests for perception quality gate, tracker, tracklet builder, and zone exclusion."""

import numpy as np

from siona_trace.core.ids import new_id
from siona_trace.core.schemas import TrackletFace
from siona_trace.core.time import now_utc
from siona_trace.ingest.interfaces import SampledFrame
from siona_trace.ingest.zone_filter import filter_excluded_zones
from siona_trace.perception.interfaces import DetectedFace
from siona_trace.perception.quality import DefaultFaceQuality
from siona_trace.perception.tracker import IoUTracker
from siona_trace.perception.tracklet import TrackletBuilder


def test_quality_gate_rejects_tiny_and_dark() -> None:
    gate = DefaultFaceQuality(min_face_px=40)
    dark_img = np.zeros((200, 200, 3), dtype=np.uint8)
    tiny_face = DetectedFace(bbox=(10, 10, 25, 25), confidence=0.9)
    res = gate.assess(dark_img, tiny_face)
    assert not res.is_usable
    assert "face_too_small" in res.reasons
    assert "too_dark" in res.reasons


def test_quality_gate_accepts_sharp_bright_face() -> None:
    gate = DefaultFaceQuality(min_face_px=40, blur_threshold=10.0)
    rng = np.random.default_rng(42)
    img = rng.integers(80, 180, size=(200, 200, 3), dtype=np.uint8)
    face = DetectedFace(bbox=(40, 40, 140, 140), confidence=0.95)
    res = gate.assess(img, face, min_quality=0.4)
    assert res.is_usable
    assert res.score >= 0.4


def test_iou_tracker_single_person() -> None:
    tracker = IoUTracker(iou_threshold=0.3, max_missed=2)
    t1 = tracker.update([DetectedFace(bbox=(50, 50, 100, 100), confidence=0.9)])
    t2 = tracker.update([DetectedFace(bbox=(55, 52, 105, 102), confidence=0.9)])
    assert len(t1) == 1 and len(t2) == 1
    assert t1[0].track_id == t2[0].track_id


def test_tracklet_builder_keeps_top_k() -> None:
    builder = TrackletBuilder(top_k=2)
    now = now_utc()
    for q in [0.3, 0.9, 0.6, 0.8]:
        builder.add_observation(
            "t_1",
            "cam-01",
            now,
            TrackletFace(quality=q, embedding_ref=new_id("m"), crop_ref=new_id("c")),
        )
    trk = builder.close_tracklet("t_1")
    assert trk is not None
    assert [f.quality for f in trk.faces] == [0.9, 0.8]


def test_zone_exclusion_drops_frames() -> None:
    now = now_utc()
    img = np.zeros((10, 10, 3), dtype=np.uint8)
    frames = iter(
        [
            SampledFrame("f1", "cam-01", "plant-1", "z-entrance", now, img),
            SampledFrame("f2", "cam-02", "plant-1", "z-restroom", now, img),
        ]
    )
    kept = list(filter_excluded_zones(frames, {"z-restroom"}))
    assert len(kept) == 1
    assert kept[0].camera_id == "cam-01"


def test_iou_tracker_two_person_crossing_paths() -> None:
    tracker = IoUTracker(iou_threshold=0.3, max_missed=2)
    # Two same-size (40x50) people walking toward each other and overlapping heavily at step 2
    for step in range(5):
        p1_x = 10 + step * 25
        p2_x = 110 - step * 25
        dets = [
            DetectedFace(bbox=(p1_x, 50, p1_x + 40, 100), confidence=0.9),
            DetectedFace(bbox=(p2_x, 50, p2_x + 40, 100), confidence=0.9),
        ]
        states = tracker.update(dets)
        assert len(states) == 2
        assert len({st.track_id for st in states}) == 2
    # Heavy overlap at step 2 must have closed both tracklets to prevent identity mixing
    assert len(tracker.pop_closed_tracks()) >= 2


def test_tracklet_purity_split() -> None:
    from siona_trace.perception.tracklet import split_impure_tracklet

    v1 = np.zeros(512, dtype=np.float32)
    v1[0] = 1.0
    v2 = np.zeros(512, dtype=np.float32)
    v2[1] = 1.0
    groups = split_impure_tracklet([v1, v1, v2, v2], sim_threshold=0.35)
    assert groups == [[0, 1], [2, 3]]
