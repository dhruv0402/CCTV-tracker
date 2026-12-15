"""Topology-based multi-camera journey linker (face vs inferred)."""

from dataclasses import dataclass
from typing import Literal
from uuid import UUID, uuid4

from siona_trace.core.schemas import SightingEvent


@dataclass(frozen=True)
class CameraEdge:
    from_camera: str
    to_camera: str
    min_gap_s: float
    max_gap_s: float


@dataclass(frozen=True)
class JourneyLink:
    link_id: UUID
    from_sighting: str
    to_sighting: str
    link_basis: Literal["face", "inferred"]
    confidence: float


class JourneyLinker:
    """Link sightings across adjacent cameras using topology, timing, and face/body evidence."""

    def link(
        self,
        sightings: list[SightingEvent],
        edges: list[CameraEdge],
    ) -> list[JourneyLink]:
        ordered = sorted(sightings, key=lambda s: s.ts_start)
        edge_map = {(e.from_camera, e.to_camera): e for e in edges}
        links: list[JourneyLink] = []

        for i, s_from in enumerate(ordered):
            for s_to in ordered[i + 1 :]:
                edge = edge_map.get((s_from.camera_id, s_to.camera_id))
                if edge is None:
                    continue
                gap_s = (s_to.ts_start - s_from.ts_end).total_seconds()
                if not (edge.min_gap_s <= gap_s <= edge.max_gap_s):
                    continue

                if s_from.person_id is not None and s_from.person_id == s_to.person_id:
                    links.append(
                        JourneyLink(
                            link_id=uuid4(),
                            from_sighting=s_from.sighting_id,
                            to_sighting=s_to.sighting_id,
                            link_basis="face",
                            confidence=min(s_from.match_score or 0.5, s_to.match_score or 0.5),
                        )
                    )
                elif s_from.person_id is not None and s_to.person_id is None:
                    # Topology + timing continuity without direct face match -> inferred
                    links.append(
                        JourneyLink(
                            link_id=uuid4(),
                            from_sighting=s_from.sighting_id,
                            to_sighting=s_to.sighting_id,
                            link_basis="inferred",
                            confidence=0.5,
                        )
                    )
        return links
