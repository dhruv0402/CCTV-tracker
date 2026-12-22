"""Benchmark comparing baseline vs. hybrid (CLAHE + quality-weighted top-K fusion)."""

from __future__ import annotations

import time
from uuid import uuid4

import numpy as np

from siona_trace.core.ids import new_id
from siona_trace.core.schemas import Tracklet, TrackletFace
from siona_trace.core.time import now_utc
from siona_trace.identity.gallery import GalleryTemplate, InMemoryGallery
from siona_trace.identity.matcher import Matcher, Thresholds
from siona_trace.perception.preprocess import normalize_illumination_clahe


def main() -> None:
    rng = np.random.default_rng(42)

    # 1. CLAHE preprocessing overhead and contrast gain on dark synthetic crops
    crops = [rng.integers(10, 60, size=(112, 112, 3), dtype=np.uint8) for _ in range(100)]
    t0 = time.perf_counter()
    normed = [normalize_illumination_clahe(c) for c in crops]
    clahe_ms = (time.perf_counter() - t0) / len(crops) * 1000.0
    raw_std = float(np.mean([c.std() for c in crops]))
    norm_std = float(np.mean([c.std() for c in normed]))

    # 2. Baseline equal-average vs. quality-weighted top-K fusion
    gallery = InMemoryGallery()
    pid = uuid4()
    enrolled = rng.normal(size=512).astype(np.float32)
    enrolled /= np.linalg.norm(enrolled)
    gallery.add_template(
        GalleryTemplate(
            template_id=uuid4(),
            person_id=pid,
            embedding=enrolled,
            model_version="hybrid-bench-0",
            quality=0.95,
        )
    )
    matcher = Matcher(gallery, model_version="hybrid-bench-0")
    thresh = Thresholds(t_high=0.45, t_low=0.30, margin=0.05)

    # 2 sharp genuine frames + 3 noisy/blurry frames
    sharp = [enrolled.copy(), (enrolled + 0.05 * rng.normal(size=512)).astype(np.float32)]
    blurry = [rng.normal(size=512).astype(np.float32) for _ in range(3)]
    embs = sharp + blurry
    weights = [0.95, 0.90, 0.10, 0.10, 0.10]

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
        top_k=2,
    )

    print(f"CLAHE avg overhead: {clahe_ms:.3f} ms/crop (n=100)")
    print(f"Contrast std: raw={raw_std:.2f} -> clahe={norm_std:.2f}")
    print(f"Baseline score (equal avg):       {s_base.match_score:.4f} ({s_base.machine_status})")
    print(f"Hybrid score (top-2 q-weighted):  {s_hyb.match_score:.4f} ({s_hyb.machine_status})")


if __name__ == "__main__":
    main()
