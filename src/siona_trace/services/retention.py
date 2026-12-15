"""Retention and deletion jobs (no PII in audit logs)."""

from datetime import datetime, timedelta

from siona_trace.core.time import now_utc
from siona_trace.services.audit import AuditService
from siona_trace.services.enrolment import EnrolmentService
from siona_trace.store.sightings import InMemorySightingStore


class RetentionService:
    """Purge expired sightings and expired visitor templates."""

    def __init__(
        self,
        store: InMemorySightingStore,
        enrolment: EnrolmentService,
        audit: AuditService,
        *,
        sighting_retention_days: int = 90,
    ) -> None:
        self._store = store
        self._enrolment = enrolment
        self._audit = audit
        self._sighting_retention_days = sighting_retention_days

    def run_purge(self, as_of: datetime | None = None) -> dict[str, int]:
        now = as_of or now_utc()
        cutoff = now - timedelta(days=self._sighting_retention_days)

        expired_sids = [sid for sid, s in self._store._items.items() if s.ts_end < cutoff]
        for sid in expired_sids:
            del self._store._items[sid]

        expired_visitors = self._enrolment.expire_visitors(as_of=now)

        self._audit.record(
            actor_id=None,
            actor_role="SYSTEM",
            action="retention.purged",
            detail={
                "sightings_deleted": len(expired_sids),
                "visitors_expired": expired_visitors,
            },
        )
        return {
            "sightings_deleted": len(expired_sids),
            "visitors_expired": expired_visitors,
        }
