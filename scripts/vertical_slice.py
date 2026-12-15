"""Vertical slice: real video -> SCRFD -> align+ArcFace -> match -> store -> review -> export."""

from pathlib import Path
from uuid import uuid4

from siona_trace.identity.gallery import InMemoryGallery
from siona_trace.identity.matcher import Matcher, Thresholds
from siona_trace.ingest.sources import FileFrameSource
from siona_trace.perception.onnx_adapters import OnnxFaceDetector, OnnxFaceEmbedder
from siona_trace.perception.quality import DefaultFaceQuality
from siona_trace.perception.tracker import IoUTracker
from siona_trace.services.audit import AuditService
from siona_trace.services.export import ExportService
from siona_trace.services.review import ReviewService
from siona_trace.store.sightings import InMemorySightingStore
from siona_trace.workers.pipeline import run_pipeline


def run_vertical_slice(
    video_path: Path = Path("data/raw/sample_cctv.avi"),
    det_path: Path = Path("models/weights/buffalo_l/det_10g.onnx"),
    emb_path: Path = Path("models/weights/buffalo_l/w600k_r50.onnx"),
) -> dict[str, object]:
    gallery = InMemoryGallery()
    store = InMemorySightingStore()
    audit = AuditService()
    matcher = Matcher(gallery, model_version="buffalo_l", settings_version=1)

    sightings = run_pipeline(
        source=FileFrameSource(str(video_path), "cam-01", "plant-1", "z-entrance"),
        site_id="plant-1",
        camera_id="cam-01",
        zone_id="z-entrance",
        excluded_zones={"z-restroom"},
        detector=OnnxFaceDetector(det_path, use_gpu=False, conf_thresh=0.5),
        quality_gate=DefaultFaceQuality(min_face_px=20, blur_threshold=10.0),
        embedder=OnnxFaceEmbedder(emb_path, use_gpu=False),
        tracker=IoUTracker(),
        matcher=matcher,
        store=store,
        thresholds=Thresholds(min_quality=0.2),
        sample_fps=5.0,
    )

    reviewed_id = None
    if sightings:
        rev = ReviewService(store, audit)
        updated = rev.review(
            sighting_id=sightings[0].sighting_id,
            reviewer_id=uuid4(),
            reviewer_role="OPERATOR",
            decision="REJECT",
            note="Vertical slice human review",
        )
        reviewed_id = updated.sighting_id

    exp = ExportService(store, audit, "vertical-slice-signing-key").export_case_evidence(
        case_id=uuid4(),
        sighting_ids=[s.sighting_id for s in sightings[:3]],
        exported_by=uuid4(),
        actor_role="INVESTIGATOR",
    )

    return {
        "sightings_stored": len(sightings),
        "reviewed_sighting_id": reviewed_id,
        "export_sha256": exp.manifest_sha256,
        "audit_ok": audit.verify_chain()[0],
    }


if __name__ == "__main__":
    res = run_vertical_slice()
    print("Vertical slice complete:", res)
