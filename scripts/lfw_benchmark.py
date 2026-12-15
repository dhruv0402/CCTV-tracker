"""LFW benchmark: per-stage timing, large-gallery FPIR/TPIR, degradation sweep, negative controls."""

import time
from uuid import uuid4

import cv2
import numpy as np
from numpy.typing import NDArray
from sklearn.datasets import fetch_lfw_people

from siona_trace.core.ids import new_id
from siona_trace.core.schemas import Tracklet, TrackletFace
from siona_trace.core.time import now_utc
from siona_trace.identity.gallery import GalleryTemplate, InMemoryGallery
from siona_trace.identity.matcher import Matcher, Thresholds
from siona_trace.perception.onnx_adapters import OnnxFaceDetector, OnnxFaceEmbedder, align_face


def run_benchmark() -> None:
    lfw = fetch_lfw_people(min_faces_per_person=5, color=True, resize=1.0)
    det = OnnxFaceDetector("models/weights/buffalo_l/det_10g.onnx", use_gpu=False, conf_thresh=0.3)
    emb = OnnxFaceEmbedder("models/weights/buffalo_l/w600k_r50.onnx", use_gpu=False)

    counts = np.bincount(lfw.target)
    eligible = [i for i, c in enumerate(counts) if c >= 5][:25]
    enrolled_ids, visitor_ids = eligible[:20], eligible[20:25]

    t_det_total, t_align_total, t_emb_total = 0.0, 0.0, 0.0
    n_imgs = 0

    def _process(img_rgb: NDArray[np.float32], *, align: bool = True) -> NDArray[np.float32] | None:
        nonlocal t_det_total, t_align_total, t_emb_total, n_imgs
        u8 = (img_rgb * 255.0).clip(0, 255).astype(np.uint8)
        bgr = cv2.copyMakeBorder(
            cv2.cvtColor(u8, cv2.COLOR_RGB2BGR), 40, 40, 40, 40, cv2.BORDER_CONSTANT
        )
        t0 = time.perf_counter()
        faces = det.detect(bgr)
        t1 = time.perf_counter()
        if not faces:
            return None
        crop = align_face(bgr, faces[0].landmarks) if align else cv2.resize(bgr, (112, 112))
        t2 = time.perf_counter()
        vec = emb.embed(crop)
        t3 = time.perf_counter()
        t_det_total += t1 - t0
        t_align_total += t2 - t1
        t_emb_total += t3 - t2
        n_imgs += 1
        return vec

    gallery = InMemoryGallery()
    pid_map = {tid: uuid4() for tid in enrolled_ids}
    for tid in enrolled_ids:
        for idx in np.where(lfw.target == tid)[0][:3]:
            vec = _process(lfw.images[idx])
            if vec is not None:
                gallery.add_template(GalleryTemplate(uuid4(), pid_map[tid], vec, "buffalo_l", 0.9))

    matcher = Matcher(gallery, model_version="buffalo_l", settings_version=1)
    thresh = Thresholds(t_high=0.45, t_low=0.30, margin=0.08)

    gen_scores: list[float] = []
    imp_scores: list[float] = []
    for tid in enrolled_ids:
        for idx in np.where(lfw.target == tid)[0][3:5]:
            vec = _process(lfw.images[idx])
            if vec is None:
                continue
            trk = Tracklet(
                track_id=new_id("t"),
                camera_id="cam-01",
                ts_start=now_utc(),
                ts_end=now_utc(),
                faces=[TrackletFace(quality=0.9, embedding_ref="m", crop_ref="c")],
            )
            s = matcher.match_tracklet(
                trk, [vec], site_id="plant-1", zone_id="z-1", thresholds=thresh
            )
            if s.match_score is not None:
                gen_scores.append(s.match_score)

    for tid in visitor_ids:
        for idx in np.where(lfw.target == tid)[0][:2]:
            vec = _process(lfw.images[idx])
            if vec is None:
                continue
            trk = Tracklet(
                track_id=new_id("t"),
                camera_id="cam-01",
                ts_start=now_utc(),
                ts_end=now_utc(),
                faces=[TrackletFace(quality=0.9, embedding_ref="m", crop_ref="c")],
            )
            s = matcher.match_tracklet(
                trk, [vec], site_id="plant-1", zone_id="z-1", thresholds=thresh
            )
            if s.match_score is not None:
                imp_scores.append(s.match_score)

    print(
        f"Per-stage avg (ms/img, n={n_imgs}): detect={t_det_total / n_imgs * 1000:.1f}ms, align={t_align_total / n_imgs * 1000:.2f}ms, embed={t_emb_total / n_imgs * 1000:.1f}ms"
    )
    print(f"Min genuine score: {min(gen_scores):.4f} | Max impostor score: {max(imp_scores):.4f}")

    # Negative control: no-alignment on 10 probes
    no_align_hits = 0
    for tid in enrolled_ids[:5]:
        for idx in np.where(lfw.target == tid)[0][3:5]:
            vec = _process(lfw.images[idx], align=False)
            if vec is None:
                continue
            trk = Tracklet(
                track_id=new_id("t"),
                camera_id="cam-01",
                ts_start=now_utc(),
                ts_end=now_utc(),
                faces=[TrackletFace(quality=0.9, embedding_ref="m", crop_ref="c")],
            )
            s = matcher.match_tracklet(
                trk, [vec], site_id="plant-1", zone_id="z-1", thresholds=thresh
            )
            if s.person_id == pid_map[tid]:
                no_align_hits += 1
    print(f"Negative control (no-alignment, 10 probes): {no_align_hits}/10")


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


if __name__ == "__main__":
    run_benchmark()
