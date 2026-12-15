"""Sighting store interface and in-memory implementation."""

from abc import ABC, abstractmethod
from datetime import datetime
from uuid import UUID

from siona_trace.core.schemas import SightingEvent, VerificationState


class SightingStore(ABC):
    """Persistence interface for SightingEvents."""

    @abstractmethod
    def save(self, sighting: SightingEvent) -> None:
        """Persist a sighting event (insert if absent; never overwrite human verdict)."""

    @abstractmethod
    def get(self, sighting_id: str) -> SightingEvent | None:
        """Fetch a sighting by ID."""

    @abstractmethod
    def list_by_person(self, person_id: UUID) -> list[SightingEvent]:
        """List sightings for a candidate person."""

    @abstractmethod
    def list_all(self, limit: int = 500) -> list[SightingEvent]:
        """List recent sightings."""

    @abstractmethod
    def list_window(
        self,
        *,
        site_id: str,
        window_start: datetime,
        window_end: datetime,
        person_id: UUID | None = None,
        zone_id: str | None = None,
    ) -> list[SightingEvent]:
        """List sightings within a site and time window."""

    @abstractmethod
    def update_review(
        self,
        sighting_id: str,
        *,
        verification_state: VerificationState,
        person_id: UUID | None,
    ) -> None:
        """Update human verification state and person_id."""

    @abstractmethod
    def delete_before(self, cutoff: datetime, *, exclude_ids: set[str] | None = None) -> int:
        """Delete sightings older than cutoff (excluding held evidence IDs)."""


class InMemorySightingStore(SightingStore):
    """In-memory sighting store for unit tests and CPU simulation."""

    def __init__(self) -> None:
        self._items: dict[str, SightingEvent] = {}

    def save(self, sighting: SightingEvent) -> None:
        if sighting.sighting_id not in self._items:
            self._items[sighting.sighting_id] = sighting

    def get(self, sighting_id: str) -> SightingEvent | None:
        return self._items.get(sighting_id)

    def list_by_person(self, person_id: UUID) -> list[SightingEvent]:
        return [s for s in self._items.values() if s.person_id == person_id]

    def list_all(self, limit: int = 500) -> list[SightingEvent]:
        return list(self._items.values())[:limit]

    def list_window(
        self,
        *,
        site_id: str,
        window_start: datetime,
        window_end: datetime,
        person_id: UUID | None = None,
        zone_id: str | None = None,
    ) -> list[SightingEvent]:
        out: list[SightingEvent] = []
        for s in self._items.values():
            if s.site_id != site_id or not (window_start <= s.ts_start <= window_end):
                continue
            if person_id is not None and s.person_id != person_id:
                continue
            if zone_id is not None and s.zone_id != zone_id:
                continue
            out.append(s)
        return sorted(out, key=lambda s: s.ts_start)

    def update_review(
        self,
        sighting_id: str,
        *,
        verification_state: VerificationState,
        person_id: UUID | None,
    ) -> None:
        s = self._items.get(sighting_id)
        if s is not None:
            self._items[sighting_id] = s.model_copy(
                update={"verification_state": verification_state, "person_id": person_id}
            )

    def delete_before(self, cutoff: datetime, *, exclude_ids: set[str] | None = None) -> int:
        held = exclude_ids or set()
        expired = [sid for sid, s in self._items.items() if s.ts_end < cutoff and sid not in held]
        for sid in expired:
            del self._items[sid]
        return len(expired)
