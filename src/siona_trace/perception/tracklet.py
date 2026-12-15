"""Tracklet builder accumulating top-K faces by quality per track."""

from dataclasses import dataclass, field
from datetime import datetime

import numpy as np
from numpy.typing import NDArray

from siona_trace.core.schemas import Tracklet, TrackletFace


def split_impure_tracklet(
    embeddings: list[NDArray[np.float32]],
    *,
    sim_threshold: float = 0.35,
) -> list[list[int]]:
    """Split a tracklet's face indices when consecutive embeddings disagree."""
    if not embeddings:
        return []
    groups: list[list[int]] = [[0]]
    for idx in range(1, len(embeddings)):
        a, b = embeddings[idx - 1], embeddings[idx]
        denom = float(np.linalg.norm(a) * np.linalg.norm(b))
        sim = float(np.dot(a, b) / denom) if denom > 0 else 0.0
        if sim < sim_threshold:
            groups.append([idx])
        else:
            groups[-1].append(idx)
    return groups


@dataclass
class _TrackBuffer:
    track_id: str
    camera_id: str
    ts_start: datetime
    ts_end: datetime
    faces: list[TrackletFace] = field(default_factory=list)


class TrackletBuilder:
    """Accumulate faces per active track and keep top-K by quality."""

    def __init__(self, top_k: int = 5) -> None:
        self._top_k = top_k
        self._buffers: dict[str, _TrackBuffer] = {}

    def add_observation(
        self,
        track_id: str,
        camera_id: str,
        ts: datetime,
        face: TrackletFace | None = None,
    ) -> None:
        buf = self._buffers.get(track_id)
        if buf is None:
            buf = _TrackBuffer(
                track_id=track_id,
                camera_id=camera_id,
                ts_start=ts,
                ts_end=ts,
            )
            self._buffers[track_id] = buf
        else:
            if ts < buf.ts_start:
                buf.ts_start = ts
            if ts > buf.ts_end:
                buf.ts_end = ts

        if face is not None:
            buf.faces.append(face)
            buf.faces.sort(key=lambda f: f.quality, reverse=True)
            if len(buf.faces) > self._top_k:
                buf.faces = buf.faces[: self._top_k]

    def close_tracklet(self, track_id: str) -> Tracklet | None:
        buf = self._buffers.pop(track_id, None)
        if buf is None:
            return None
        return Tracklet(
            track_id=buf.track_id,
            camera_id=buf.camera_id,
            ts_start=buf.ts_start,
            ts_end=buf.ts_end,
            faces=buf.faces,
        )

    def flush_all(self) -> list[Tracklet]:
        return [
            Tracklet(
                track_id=buf.track_id,
                camera_id=buf.camera_id,
                ts_start=buf.ts_start,
                ts_end=buf.ts_end,
                faces=buf.faces,
            )
            for buf in self._buffers.values()
        ]
