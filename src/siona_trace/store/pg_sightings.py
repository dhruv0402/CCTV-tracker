"""PostgreSQL SightingStore implementation."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import create_engine, text

from siona_trace.core.schemas import SightingEvent, VerificationState
from siona_trace.store.sightings import SightingStore

_SELECT_COLS = (
    "sighting_id, site_id, camera_id, zone_id, track_id, ts_start, ts_end, "
    "person_id, machine_status, match_score, runner_up_score, face_quality, "
    "evidence, flag_conflict, verification_state, thumbnail_ref, clip_ref, "
    "model_version, settings_version"
)


class PostgresSightingStore(SightingStore):
    """Production PostgreSQL-backed SightingStore."""

    def __init__(self, database_sync_url: str) -> None:
        self._engine = create_engine(database_sync_url, pool_pre_ping=True)

    def save(self, sighting: SightingEvent) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                text(
                    """
                    INSERT INTO sightings (
                        sighting_id, site_id, camera_id, zone_id, track_id,
                        ts_start, ts_end, person_id, machine_status, match_score,
                        runner_up_score, face_quality, evidence, flag_conflict,
                        verification_state, thumbnail_ref, clip_ref, model_version, settings_version
                    ) VALUES (
                        :sighting_id, :site_id, :camera_id, :zone_id, :track_id,
                        :ts_start, :ts_end, :person_id, :machine_status, :match_score,
                        :runner_up_score, :face_quality, :evidence, :flag_conflict,
                        :verification_state, :thumbnail_ref, :clip_ref,
                        :model_version, :settings_version
                    )
                    ON CONFLICT (sighting_id) DO NOTHING
                    """
                ),
                {
                    "sighting_id": sighting.sighting_id,
                    "site_id": sighting.site_id,
                    "camera_id": sighting.camera_id,
                    "zone_id": sighting.zone_id,
                    "track_id": sighting.track_id,
                    "ts_start": sighting.ts_start,
                    "ts_end": sighting.ts_end,
                    "person_id": str(sighting.person_id) if sighting.person_id else None,
                    "machine_status": sighting.machine_status,
                    "match_score": sighting.match_score,
                    "runner_up_score": sighting.runner_up_score,
                    "face_quality": sighting.face_quality,
                    "evidence": sighting.evidence,
                    "flag_conflict": sighting.flag_conflict,
                    "verification_state": sighting.verification_state,
                    "thumbnail_ref": sighting.thumbnail_ref,
                    "clip_ref": sighting.clip_ref,
                    "model_version": sighting.model_version,
                    "settings_version": sighting.settings_version,
                },
            )

    def get(self, sighting_id: str) -> SightingEvent | None:
        with self._engine.connect() as conn:
            row = (
                conn.execute(
                    text(f"SELECT {_SELECT_COLS} FROM sightings WHERE sighting_id = :sid"),
                    {"sid": sighting_id},
                )
                .mappings()
                .first()
            )
        if row is None:
            return None
        return SightingEvent(**dict(row))

    def list_by_person(self, person_id: UUID) -> list[SightingEvent]:
        with self._engine.connect() as conn:
            rows = (
                conn.execute(
                    text(
                        f"SELECT {_SELECT_COLS} FROM sightings "
                        "WHERE person_id = :pid ORDER BY ts_start"
                    ),
                    {"pid": str(person_id)},
                )
                .mappings()
                .all()
            )
        return [SightingEvent(**dict(r)) for r in rows]

    def list_all(self, limit: int = 500) -> list[SightingEvent]:
        with self._engine.connect() as conn:
            rows = (
                conn.execute(
                    text(f"SELECT {_SELECT_COLS} FROM sightings ORDER BY ts_start DESC LIMIT :lim"),
                    {"lim": limit},
                )
                .mappings()
                .all()
            )
        return [SightingEvent(**dict(r)) for r in rows]

    def list_window(
        self,
        *,
        site_id: str,
        window_start: datetime,
        window_end: datetime,
        person_id: UUID | None = None,
        zone_id: str | None = None,
    ) -> list[SightingEvent]:
        clauses = ["site_id = :site_id", "ts_start >= :ws", "ts_start <= :we"]
        params: dict[str, object] = {"site_id": site_id, "ws": window_start, "we": window_end}
        if person_id is not None:
            clauses.append("person_id = :pid")
            params["pid"] = str(person_id)
        if zone_id is not None:
            clauses.append("zone_id = :zid")
            params["zid"] = zone_id
        sql = (
            f"SELECT {_SELECT_COLS} FROM sightings WHERE {' AND '.join(clauses)} ORDER BY ts_start"
        )
        with self._engine.connect() as conn:
            rows = conn.execute(text(sql), params).mappings().all()
        return [SightingEvent(**dict(r)) for r in rows]

    def update_review(
        self,
        sighting_id: str,
        *,
        verification_state: VerificationState,
        person_id: UUID | None,
    ) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                text(
                    "UPDATE sightings SET verification_state = :vs, person_id = :pid "
                    "WHERE sighting_id = :sid"
                ),
                {
                    "vs": verification_state,
                    "pid": str(person_id) if person_id else None,
                    "sid": sighting_id,
                },
            )

    def delete_before(self, cutoff: datetime, *, exclude_ids: set[str] | None = None) -> int:
        with self._engine.begin() as conn:
            if exclude_ids:
                res = conn.execute(
                    text(
                        "DELETE FROM sightings WHERE ts_end < :cutoff AND sighting_id != ALL(:held)"
                    ),
                    {"cutoff": cutoff, "held": list(exclude_ids)},
                )
            else:
                res = conn.execute(
                    text("DELETE FROM sightings WHERE ts_end < :cutoff"),
                    {"cutoff": cutoff},
                )
            return int(res.rowcount or 0)
