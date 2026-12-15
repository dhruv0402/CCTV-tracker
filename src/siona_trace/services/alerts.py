"""Restricted-zone alert service (strictly candidate wording)."""

from uuid import UUID

from siona_trace.core.ids import new_id
from siona_trace.core.schemas import Alert, SightingEvent
from siona_trace.core.time import now_utc


class AlertService:
    """Evaluate sightings in restricted/critical zones and emit candidate-only alerts."""

    def __init__(
        self,
        restricted_zones: set[str],
        zone_permissions: dict[str, set[UUID]],
        *,
        unknown_cooldown_s: float = 30.0,
    ) -> None:
        self._restricted_zones = restricted_zones
        self._zone_permissions = zone_permissions
        self._unknown_cooldown_s = unknown_cooldown_s
        self._seen_keys: set[tuple[str, str]] = set()
        self._last_unknown_by_zone: dict[str, float] = {}
        self._acked_alerts: set[str] = set()

    def acknowledge(self, alert_id: str) -> None:
        self._acked_alerts.add(alert_id)

    def is_acknowledged(self, alert_id: str) -> bool:
        return alert_id in self._acked_alerts

    def evaluate(self, sighting: SightingEvent) -> Alert | None:
        if sighting.zone_id not in self._restricted_zones:
            return None
        key = (sighting.track_id, sighting.zone_id)
        if key in self._seen_keys:
            return None
        self._seen_keys.add(key)
        if sighting.person_id is None:
            ts_sec = sighting.ts_start.timestamp()
            last = self._last_unknown_by_zone.get(sighting.zone_id)
            if last is not None and (ts_sec - last) < self._unknown_cooldown_s:
                return None
            self._last_unknown_by_zone[sighting.zone_id] = ts_sec
        if sighting.person_id is None:
            return Alert(
                alert_id=new_id("al"),
                site_id=sighting.site_id,
                zone_id=sighting.zone_id,
                sighting_id=sighting.sighting_id,
                person_id=None,
                match_score=None,
                message=(
                    f"Unidentified person ({sighting.machine_status}) detected "
                    f"in Zone {sighting.zone_id}. Needs review."
                ),
                ts=now_utc(),
            )
        allowed = self._zone_permissions.get(sighting.zone_id, set())
        if sighting.person_id in allowed:
            return None

        score_str = f"{sighting.match_score:.2f}" if sighting.match_score is not None else "N/A"
        return Alert(
            alert_id=new_id("al"),
            site_id=sighting.site_id,
            zone_id=sighting.zone_id,
            sighting_id=sighting.sighting_id,
            person_id=sighting.person_id,
            match_score=sighting.match_score,
            message=(
                f"Candidate match to {sighting.person_id} (score {score_str}) "
                f"in Zone {sighting.zone_id}. Needs review."
            ),
            ts=now_utc(),
        )
