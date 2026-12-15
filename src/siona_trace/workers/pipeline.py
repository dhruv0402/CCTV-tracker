"""End-to-end perception-to-sighting pipeline worker and NATS publisher."""

from uuid import UUID

import nats
import numpy as np
from numpy.typing import NDArray

from siona_trace.core.config import get_settings
from siona_trace.core.ids import new_id
from siona_trace.core.logging import get_logger
from siona_trace.core.schemas import DoorEvent, SightingEvent, TrackletFace
from siona_trace.identity.door_fusion import fuse_door_events
from siona_trace.identity.matcher import Matcher, Thresholds
from siona_trace.ingest.interfaces import FrameSource
from siona_trace.ingest.zone_filter import filter_excluded_zones
from siona_trace.perception.interfaces import FaceDetector, FaceEmbedder, FaceQuality, Tracker
from siona_trace.perception.onnx_adapters import align_face
from siona_trace.perception.tracklet import TrackletBuilder
from siona_trace.services.alerts import AlertService
from siona_trace.store.sightings import SightingStore

logger = get_logger(__name__)


def run_pipeline(
    *,
    source: FrameSource,
    site_id: str,
    camera_id: str,
    zone_id: str,
    excluded_zones: set[str],
    detector: FaceDetector,
    quality_gate: FaceQuality,
    embedder: FaceEmbedder,
    tracker: Tracker,
    matcher: Matcher,
    store: SightingStore,
    thresholds: Thresholds | None = None,
    door_events: list[DoorEvent] | None = None,
    employee_code_to_pid: dict[str, UUID] | None = None,
    door_to_camera_ids: dict[str, set[str]] | None = None,
    alert_service: AlertService | None = None,
    sample_fps: float = 5.0,
) -> list[SightingEvent]:
    """Unified pipeline: FrameSource -> zone filter -> detect -> align+embed -> match -> store."""
    builder = TrackletBuilder(top_k=5)
    embeddings_by_track: dict[str, list[NDArray[np.float32]]] = {}
    emitted: list[SightingEvent] = []
    thresh = thresholds or Thresholds()

    def _close_and_match(tid: str) -> None:
        trk = builder.close_tracklet(tid)
        if trk is None:
            return
        embs = embeddings_by_track.pop(tid, [])
        sighting = matcher.match_tracklet(
            trk, embs, site_id=site_id, zone_id=zone_id, thresholds=thresh
        )
        if door_events and employee_code_to_pid is not None:
            sighting = fuse_door_events(
                sighting,
                door_events,
                employee_code_to_pid,
                door_to_camera_ids=door_to_camera_ids,
            )
        store.save(sighting)
        if alert_service is not None:
            alert_service.evaluate(sighting)
        emitted.append(sighting)

    source.open()
    try:
        for frame in filter_excluded_zones(
            source.read_frames(sample_fps=sample_fps), excluded_zones
        ):
            dets = detector.detect(frame.image)
            tracks = tracker.update(dets)
            for trk_state in tracks:
                det = next((d for d in dets if d.bbox == trk_state.bbox), dets[0])
                q = quality_gate.assess(frame.image, det, min_quality=thresh.min_quality)
                face_obs: TrackletFace | None = None
                if q.is_usable:
                    aligned = align_face(frame.image, det.landmarks)
                    emb = embedder.embed(aligned)
                    embeddings_by_track.setdefault(trk_state.track_id, []).append(emb)
                    face_obs = TrackletFace(
                        quality=q.score,
                        embedding_ref=new_id("mem"),
                        crop_ref=new_id("obj"),
                    )
                builder.add_observation(trk_state.track_id, camera_id, frame.ts, face_obs)
            for closed_id in tracker.pop_closed_tracks():
                _close_and_match(closed_id)
    finally:
        source.close()

    for remaining in builder.flush_all():
        embs = embeddings_by_track.pop(remaining.track_id, [])
        sighting = matcher.match_tracklet(
            remaining, embs, site_id=site_id, zone_id=zone_id, thresholds=thresh
        )
        store.save(sighting)
        if alert_service is not None:
            alert_service.evaluate(sighting)
        emitted.append(sighting)

    return emitted


async def publish_sighting(sighting: SightingEvent) -> None:
    """Publish a SightingEvent to NATS JetStream with Nats-Msg-Id = sighting_id."""
    settings = get_settings()
    nc = await nats.connect(settings.nats_url)
    try:
        js = nc.jetstream()
        subject = f"sightings.{sighting.site_id}"
        await js.publish(
            subject,
            sighting.model_dump_json().encode("utf-8"),
            headers={"Nats-Msg-Id": sighting.sighting_id},
        )
        logger.info("sighting_published", sighting_id=sighting.sighting_id, subject=subject)
    finally:
        await nc.close()
