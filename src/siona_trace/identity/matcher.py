"""Identity matcher implementing TRD Section 5 (two thresholds + margin + top-N)."""

from collections import defaultdict
from dataclasses import dataclass
from uuid import UUID

import numpy as np
from numpy.typing import NDArray

from siona_trace.core.ids import new_id
from siona_trace.core.schemas import MachineStatus, SightingEvent, Tracklet
from siona_trace.identity.gallery import Gallery


@dataclass(frozen=True)
class Thresholds:
    t_high: float = 0.70
    t_low: float = 0.50
    margin: float = 0.10
    min_quality: float = 0.40
    top_n: int = 3


def cosine_similarity(a: NDArray[np.float32], b: NDArray[np.float32]) -> float:
    """Compute cosine similarity between two L2-normalised vectors."""
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0.0:
        return 0.0
    return float(np.dot(a, b) / denom)


class Matcher:
    """Match tracklet face embeddings against the gallery.

    Never sets VERIFIED_BY_HUMAN; all outputs are candidates with verification_state='UNVERIFIED'.
    """

    def __init__(
        self, gallery: Gallery, model_version: str = "face-dev-0", settings_version: int = 1
    ) -> None:
        self._gallery = gallery
        self._model_version = model_version
        self._settings_version = settings_version

    def match_tracklet(
        self,
        tracklet: Tracklet,
        face_embeddings: list[NDArray[np.float32]],
        *,
        site_id: str,
        zone_id: str,
        thresholds: Thresholds,
        quality_weights: list[float] | None = None,
        top_k: int | None = None,
    ) -> SightingEvent:
        if not tracklet.faces or not face_embeddings:
            return SightingEvent(
                sighting_id=new_id("s"),
                site_id=site_id,
                camera_id=tracklet.camera_id,
                zone_id=zone_id,
                track_id=tracklet.track_id,
                ts_start=tracklet.ts_start,
                ts_end=tracklet.ts_end,
                person_id=None,
                machine_status="UNUSABLE_FACE",
                match_score=None,
                runner_up_score=None,
                face_quality=None,
                evidence=[],
                verification_state="UNVERIFIED",
                clip_ref=tracklet.clip_ref,
                model_version=self._model_version,
                settings_version=self._settings_version,
            )

        templates = [
            t for t in self._gallery.all_templates() if t.model_version == self._model_version
        ]
        per_person_scores: dict[UUID, list[float]] = defaultdict(list)

        if templates:
            # Vectorised matrix multiply: (F, 512) @ (512, T) -> (F, T)
            emb_mat = np.stack(face_embeddings, axis=0).astype(np.float32)
            emb_norms = np.linalg.norm(emb_mat, axis=1, keepdims=True)
            emb_mat = np.divide(emb_mat, np.maximum(emb_norms, 1e-12))

            gal_mat = np.stack([t.embedding for t in templates], axis=0).astype(np.float32)
            gal_norms = np.linalg.norm(gal_mat, axis=1, keepdims=True)
            gal_mat = np.divide(gal_mat, np.maximum(gal_norms, 1e-12))

            sim_matrix = emb_mat @ gal_mat.T  # shape (num_faces, num_templates)
            for f_idx in range(sim_matrix.shape[0]):
                face_best_by_person: dict[UUID, float] = {}
                for t_idx, tmpl in enumerate(templates):
                    sim = float(sim_matrix[f_idx, t_idx])
                    prev = face_best_by_person.get(tmpl.person_id)
                    if prev is None or sim > prev:
                        face_best_by_person[tmpl.person_id] = sim
                for pid, score in face_best_by_person.items():
                    per_person_scores[pid].append(score)

            if quality_weights is not None and len(quality_weights) == sim_matrix.shape[0]:
                weights = np.array([max(0.0, float(w)) for w in quality_weights], dtype=np.float32)
            else:
                weights = np.ones(sim_matrix.shape[0], dtype=np.float32)
            for pid, scores in per_person_scores.items():
                arr = np.array(scores, dtype=np.float32)
                w = weights[: len(arr)]
                if top_k is not None and top_k > 0 and len(arr) > top_k:
                    idx = np.argsort(w)[-top_k:]
                    arr = arr[idx]
                    w = w[idx]
                w_sum = float(np.sum(w))
                per_person_scores[pid] = [
                    float(np.sum(arr * w) / w_sum) if w_sum > 0 else float(np.mean(arr))
                ]

        # Aggregate across faces by mean of top-N
        aggregated: list[tuple[UUID, float]] = []
        for pid, scores in per_person_scores.items():
            top_scores = sorted(scores, reverse=True)[: thresholds.top_n]
            aggregated.append((pid, sum(top_scores) / len(top_scores)))

        aggregated.sort(key=lambda x: x[1], reverse=True)

        best_pid: UUID | None = aggregated[0][0] if aggregated else None
        best_score: float = aggregated[0][1] if aggregated else 0.0
        runner_up_score: float = aggregated[1][1] if len(aggregated) > 1 else 0.0

        status: MachineStatus
        if (
            best_pid is not None
            and best_score >= thresholds.t_high
            and (best_score - runner_up_score) >= thresholds.margin
        ):
            status = "HIGH_CANDIDATE"
        elif best_pid is not None and best_score >= thresholds.t_low:
            status = "REVIEW_CANDIDATE"
        else:
            status = "UNKNOWN"
            best_pid = None

        best_quality = max(f.quality for f in tracklet.faces)

        return SightingEvent(
            sighting_id=new_id("s"),
            site_id=site_id,
            camera_id=tracklet.camera_id,
            zone_id=zone_id,
            track_id=tracklet.track_id,
            ts_start=tracklet.ts_start,
            ts_end=tracklet.ts_end,
            person_id=best_pid,
            machine_status=status,
            match_score=round(best_score, 4) if aggregated else None,
            runner_up_score=round(runner_up_score, 4) if len(aggregated) > 1 else None,
            face_quality=best_quality,
            evidence=["face"],
            verification_state="UNVERIFIED",
            clip_ref=tracklet.clip_ref,
            model_version=self._model_version,
            settings_version=self._settings_version,
        )
