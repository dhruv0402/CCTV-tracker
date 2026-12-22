from __future__ import annotations

from uuid import uuid4

import numpy as np

from siona_trace.core.ids import new_id
from siona_trace.core.schemas import Tracklet, TrackletFace
from siona_trace.core.time import now_utc
from siona_trace.identity.gallery import GalleryTemplate, InMemoryGallery
from siona_trace.identity.matcher import Matcher, Thresholds
from siona_trace.perception.preprocess import normalize_illumination_clahe


def test_clahe_preserves_shape_and_boosts_low_light_contrast() -> None:
    rng = np.random.default_rng(7)
    dark = rng.integers(10, 50, size=(112, 112, 3), dtype=np.uint8)
    out = normalize_illumination_clahe(dark)
    assert out.shape == dark.shape
    assert out.dtype == np.uint8
    assert float(out.std()) > float(dark.std())


def test_matcher_quality_weighted_top_k_prioritizes_sharp_frames() -> None:
    rng = np.random.default_rng(7)
    gallery = InMemoryGallery()
    pid = uuid4()
    enrolled = rng.normal(size=512).astype(np.float32)
    enrolled /= np.linalg.norm(enrolled)
    gallery.add_template(
        GalleryTemplate(
            template_id=uuid4(),
            person_id=pid,
            embedding=enrolled,
            model_version="m",
            quality=0.95,
        )
    )
    matcher = Matcher(gallery, model_version="m")
    thresh = Thresholds(t_high=0.45, t_low=0.30, margin=0.05)

    noisy = rng.normal(size=512).astype(np.float32)
    noisy /= np.linalg.norm(noisy)
    embs = [enrolled.copy(), noisy, noisy]
    weights = [0.95, 0.05, 0.05]

    trk = Tracklet(
        track_id=new_id("t"),
        camera_id="cam-01",
        ts_start=now_utc(),
        ts_end=now_utc(),
        faces=[TrackletFace(quality=w, embedding_ref="m", crop_ref="c") for w in weights],
    )
    s_base = matcher.match_tracklet(trk, embs, site_id="plant-1", zone_id="z-1", thresholds=thresh)
    s_hyb = matcher.match_tracklet(
        trk,
        embs,
        site_id="plant-1",
        zone_id="z-1",
        thresholds=thresh,
        quality_weights=weights,
        top_k=1,
    )
    assert s_hyb.match_score is not None and s_base.match_score is not None
    assert s_hyb.match_score > s_base.match_score
    assert s_hyb.machine_status == "HIGH_CANDIDATE"
