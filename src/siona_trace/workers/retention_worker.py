"""Background TTL retention sweeper protecting pinned case evidence."""

from __future__ import annotations

import threading
from datetime import timedelta

from siona_trace.core.time import now_utc
from siona_trace.services.cases import CaseService
from siona_trace.services.retention import RetentionService


class RetentionSweeper:
    """Periodically purges expired unverified sightings while preserving case evidence."""

    def __init__(
        self,
        retention: RetentionService,
        cases: CaseService,
        *,
        interval_s: float = 3600.0,
    ) -> None:
        self._retention = retention
        self._cases = cases
        self._interval_s = interval_s
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    def run_once(self) -> int:
        pinned: set[str] = set()
        for rec in self._cases._cases.values():
            pinned.update(rec.pinned_sighting_ids)
        cutoff = now_utc() - timedelta(days=self._retention._sighting_retention_days)
        return self._retention._store.delete_before(cutoff, exclude_ids=pinned)

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)

    def _loop(self) -> None:
        while not self._stop_event.is_set():
            self.run_once()
            self._stop_event.wait(self._interval_s)
