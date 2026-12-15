"""Pydantic v2 event and domain schemas per 04_DATA_AND_API_SPEC.md."""

import math
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, Field, model_validator

MachineStatus = Literal["HIGH_CANDIDATE", "REVIEW_CANDIDATE", "UNKNOWN", "UNUSABLE_FACE"]
VerificationState = Literal["UNVERIFIED", "VERIFIED_BY_HUMAN", "REJECTED_BY_HUMAN"]


class FrameRef(BaseModel):
    """Reference to a sampled frame in shared memory or ring buffer."""

    frame_id: str
    camera_id: str
    site_id: str
    zone_id: str
    ts: AwareDatetime
    ring_ref: str


class TrackletFace(BaseModel):
    """Face observation within a tracklet."""

    quality: float = Field(ge=0.0, le=1.0)
    embedding_ref: str
    crop_ref: str


class Tracklet(BaseModel):
    """Closed per-camera person tracklet."""

    track_id: str
    camera_id: str
    ts_start: AwareDatetime
    ts_end: AwareDatetime
    faces: list[TrackletFace] = Field(default_factory=list)
    body_embedding_ref: str | None = None
    clip_ref: str | None = None


class IngestSighting(BaseModel):
    """Ingest payload for SightingEvent (never accepts verification_state from client)."""

    sighting_id: str
    site_id: str
    camera_id: str
    zone_id: str
    track_id: str
    ts_start: AwareDatetime
    ts_end: AwareDatetime
    person_id: UUID | None = None
    machine_status: MachineStatus
    match_score: float | None = None
    runner_up_score: float | None = None
    face_quality: float | None = None
    evidence: list[str] = Field(default_factory=list)
    flag_conflict: bool = False
    thumbnail_ref: str | None = None
    clip_ref: str | None = None
    model_version: str
    settings_version: int

    @model_validator(mode="after")
    def _validate_scores_and_status(self) -> "IngestSighting":
        for val in (self.match_score, self.runner_up_score, self.face_quality):
            if val is not None and not math.isfinite(val):
                raise ValueError("Score/quality must be finite.")
        if self.machine_status == "UNKNOWN" and self.person_id is not None:
            raise ValueError("UNKNOWN sighting must not have person_id.")
        return self


class SightingEvent(IngestSighting):
    """Identity resolution output for a tracklet."""

    verification_state: VerificationState = "UNVERIFIED"


class DoorEvent(BaseModel):
    """Access-control door reader event."""

    door_id: str
    site_id: str
    employee_code: str
    ts: datetime
    result: Literal["GRANTED", "DENIED"]


class Alert(BaseModel):
    """Restricted-zone or system alert (candidate wording only)."""

    alert_id: str
    site_id: str
    zone_id: str
    sighting_id: str
    person_id: UUID | None = None
    match_score: float | None = None
    message: str
    ts: datetime


class HealthHeartbeat(BaseModel):
    """Component health heartbeat."""

    component: str
    site_id: str
    status: Literal["OK", "DEGRADED", "DOWN", "CLOCK_SUSPECT"]
    ts: datetime
    detail: dict[str, str | float | int] = Field(default_factory=dict)
