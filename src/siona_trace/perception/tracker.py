"""Per-camera IoU tracker (ByteTrack-style) producing stable track_ids."""

from dataclasses import dataclass

from siona_trace.core.ids import new_id
from siona_trace.perception.interfaces import DetectedFace, Tracker, TrackState


def _iou(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> float:
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    iw, ih = max(0.0, ix2 - ix1), max(0.0, iy2 - iy1)
    inter = iw * ih
    if inter <= 0.0:
        return 0.0
    area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
    area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
    union = area_a + area_b - inter
    return inter / union if union > 0.0 else 0.0


@dataclass
class _ActiveTrack:
    track_id: str
    bbox: tuple[float, float, float, float]
    confidence: float
    age: int = 1
    missed: int = 0


class IoUTracker(Tracker):
    """Simple per-camera IoU tracker with max_missed frames before closing."""

    def __init__(self, iou_threshold: float = 0.3, max_missed: int = 5) -> None:
        self._iou_threshold = iou_threshold
        self._max_missed = max_missed
        self._tracks: dict[str, _ActiveTrack] = {}
        self._closed: list[str] = []

    def update(self, detections: list[DetectedFace]) -> list[TrackState]:
        matched_tracks: set[str] = set()
        active_states: list[TrackState] = []

        for det in detections:
            best_id: str | None = None
            best_iou = self._iou_threshold
            for tid, trk in self._tracks.items():
                if tid in matched_tracks:
                    continue
                score = _iou(trk.bbox, det.bbox)
                if score >= best_iou:
                    best_iou = score
                    best_id = tid

            if best_id is not None:
                trk = self._tracks[best_id]
                trk.bbox = det.bbox
                trk.confidence = det.confidence
                trk.age += 1
                trk.missed = 0
                matched_tracks.add(best_id)
                active_states.append(
                    TrackState(
                        track_id=trk.track_id,
                        bbox=trk.bbox,
                        confidence=trk.confidence,
                        age=trk.age,
                    )
                )
            else:
                tid = new_id("t")
                trk = _ActiveTrack(track_id=tid, bbox=det.bbox, confidence=det.confidence)
                self._tracks[tid] = trk
                matched_tracks.add(tid)
                active_states.append(
                    TrackState(track_id=tid, bbox=det.bbox, confidence=det.confidence, age=1)
                )

        to_close: list[str] = []
        for tid, trk in self._tracks.items():
            if tid not in matched_tracks:
                trk.missed += 1
                if trk.missed > self._max_missed:
                    to_close.append(tid)

        for tid in to_close:
            del self._tracks[tid]
            self._closed.append(tid)

        # Heavy-overlap guard: if two active tracks overlap >= 0.5 IoU, close both and restart
        # so two people's faces never mix into one tracklet.
        active_ids = [s.track_id for s in active_states]
        overlap_close: set[str] = set()
        for i in range(len(active_states)):
            for j in range(i + 1, len(active_states)):
                if _iou(active_states[i].bbox, active_states[j].bbox) >= 0.5:
                    overlap_close.add(active_ids[i])
                    overlap_close.add(active_ids[j])
        for tid in overlap_close:
            if tid in self._tracks:
                del self._tracks[tid]
                self._closed.append(tid)

        return active_states

    def pop_closed_tracks(self) -> list[str]:
        closed = list(self._closed)
        self._closed.clear()
        return closed
