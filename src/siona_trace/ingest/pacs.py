"""Vendor-agnostic Physical Access Control System (PACS) normalization adapter."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from siona_trace.core.schemas import DoorEvent

PacsResult = Literal["GRANTED", "DENIED", "DOOR_FORCED", "DOOR_HELD_OPEN"]

_RESULT_MAP: dict[str, PacsResult] = {
    "GRANTED": "GRANTED",
    "ACCESS_GRANTED": "GRANTED",
    "OK": "GRANTED",
    "ALLOW": "GRANTED",
    "DENIED": "DENIED",
    "ACCESS_DENIED": "DENIED",
    "REJECT": "DENIED",
    "DOOR_FORCED": "DOOR_FORCED",
    "FORCED": "DOOR_FORCED",
    "DOOR_HELD_OPEN": "DOOR_HELD_OPEN",
    "HELD_OPEN": "DOOR_HELD_OPEN",
}


@dataclass(frozen=True)
class PerDoorWindow:
    """Asymmetric fusion window around a sighting for a specific door."""

    before_s: float = 5.0
    after_s: float = 5.0

    def matches(self, event_ts: datetime, sighting_ts: datetime) -> bool:
        delta_s = (event_ts - sighting_ts).total_seconds()
        return -self.before_s <= delta_s <= self.after_s


class PacsNormalizer:
    """Normalizes vendor badge-swipe payloads into DoorEvent with idempotency."""

    def __init__(self, *, site_id: str) -> None:
        self._site_id = site_id
        self._seen: set[str] = set()

    @staticmethod
    def make_idempotency_key(panel_id: str, event_seq_id: str, ts: datetime) -> str:
        return f"{panel_id}:{event_seq_id}:{ts.isoformat()}"

    def normalize(
        self,
        *,
        panel_id: str,
        event_seq_id: str,
        door_id: str,
        employee_code: str,
        ts: datetime,
        raw_result: str,
    ) -> DoorEvent | None:
        """Return a DoorEvent, or None if this event was already processed."""
        key = self.make_idempotency_key(panel_id, event_seq_id, ts)
        if key in self._seen:
            return None
        self._seen.add(key)

        norm = _RESULT_MAP.get(raw_result.strip().upper(), "DENIED")
        result: Literal["GRANTED", "DENIED"] = "GRANTED" if norm == "GRANTED" else "DENIED"
        return DoorEvent(
            site_id=self._site_id,
            door_id=door_id,
            employee_code=employee_code,
            ts=ts,
            result=result,
        )
