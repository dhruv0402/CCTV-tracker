"""Deterministic CI smoke check for gallery + matcher pipeline (no scikit-learn)."""

from __future__ import annotations

from uuid import uuid4

import numpy as np
from numpy.typing import NDArray

from siona_trace.core.ids import new_id
from siona_trace.core.schemas import Tracklet, TrackletFace
from siona_trace.core.time import now_utc
from siona_trace.identity.gallery import GalleryTemplate, InMemoryGallery
from siona_trace.identity.matcher import Matcher, Thresholds


def eval_ci_smoke(seed: int = 42, n_identities: int = 5) -> dict[str, float]:
    """Deterministic 5-identity CI smoke check for gallery + matcher pipeline."""
    rng = np.random.default_rng(seed)
    gallery = InMemoryGallery()
    pids = [uuid4() for _ in range(n_identities)]
    vecs: list[NDArray[np.float32]] = []
    for pid in pids:
        v = rng.normal(size=512).astype(np.float32)
        v /= np.linalg.norm(v)
        vecs.append(v)
        gallery.add_template(
            GalleryTemplate(
                template_id=uuid4(),
                person_id=pid,
                embedding=v,
                model_version="ci-smoke-0",
                quality=0.95,
            )
        )
    matcher = Matcher(gallery, model_version="ci-smoke-0")
    thresh = Thresholds(t_high=0.45, t_low=0.30, margin=0.05)
    hits = 0
    for pid, v in zip(pids, vecs, strict=True):
        noisy = (v + 0.05 * rng.normal(size=512)).astype(np.float32)
        noisy /= np.linalg.norm(noisy)
        trk = Tracklet(
            track_id=new_id("t"),
            camera_id="cam-01",
            ts_start=now_utc(),
            ts_end=now_utc(),
            faces=[TrackletFace(quality=0.9, embedding_ref="m", crop_ref="c")],
        )
        s = matcher.match_tracklet(
            trk, [noisy], site_id="plant-1", zone_id="z-1", thresholds=thresh
        )
        if s.person_id == pid and s.machine_status == "HIGH_CANDIDATE":
            hits += 1
    imp_hits = 0
    for _ in range(5):
        iv = rng.normal(size=512).astype(np.float32)
        iv /= np.linalg.norm(iv)
        trk = Tracklet(
            track_id=new_id("t"),
            camera_id="cam-01",
            ts_start=now_utc(),
            ts_end=now_utc(),
            faces=[TrackletFace(quality=0.9, embedding_ref="m", crop_ref="c")],
        )
        s = matcher.match_tracklet(trk, [iv], site_id="plant-1", zone_id="z-1", thresholds=thresh)
        if s.machine_status == "HIGH_CANDIDATE":
            imp_hits += 1
    return {"tpir": hits / n_identities, "fpir": imp_hits / 5.0}
