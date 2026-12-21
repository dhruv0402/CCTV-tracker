from __future__ import annotations

import time
from datetime import timedelta
from uuid import uuid4

from siona_trace.core.schemas import SightingEvent
from siona_trace.core.time import now_utc
from siona_trace.identity.gallery import InMemoryGallery
from siona_trace.ingest.watchdog import RtspWatchdog
from siona_trace.services.audit import AuditService
from siona_trace.services.cases import CaseService
from siona_trace.services.retention import RetentionService
from siona_trace.store.sightings import InMemorySightingStore
from siona_trace.workers.retention_worker import RetentionSweeper


def test_rtsp_watchdog_bounded_buffer_and_reconnect() -> None:
    calls = 0

    def read_fn() -> str | None:
        nonlocal calls
        calls += 1
        if calls == 1:
            return None  # trigger reconnect
        return f"frame-{calls}"

    wd = RtspWatchdog(
        read_fn,
        max_buffer=2,
        stall_timeout_s=0.05,
        base_backoff_s=0.01,
        max_backoff_s=0.02,
    )
    wd.start()
    time.sleep(0.08)
    wd.stop()

    assert wd.reconnect_count >= 1
    assert wd.frames_dropped >= 1
    assert wd.pop_latest() is not None


def test_retention_sweeper_preserves_pinned_evidence() -> None:
    store = InMemorySightingStore()
    audit = AuditService()
    cases = CaseService(store, audit)
    retention = RetentionService(store, InMemoryGallery(), audit, sighting_retention_days=7)

    old_ts = now_utc() - timedelta(days=30)
    for sid in ("s_old_free", "s_old_pinned"):
        store.save(
            SightingEvent(
                sighting_id=sid,
                site_id="plant-1",
                camera_id="cam-01",
                zone_id="z-stores",
                track_id="t1",
                ts_start=old_ts,
                ts_end=old_ts,
                machine_status="UNKNOWN",
                model_version="m",
                settings_version=1,
            )
        )

    inv = uuid4()
    c = cases.create_case(
        site_id="plant-1",
        opened_by=inv,
        actor_role="INVESTIGATOR",
        reason="Keep pinned",
        window_start=old_ts - timedelta(hours=1),
        window_end=old_ts + timedelta(hours=1),
        scope_zone_ids=["z-stores"],
    )
    cases.pin_evidence(
        c.case_id, sighting_id="s_old_pinned", actor_id=inv, actor_role="INVESTIGATOR"
    )

    sweeper = RetentionSweeper(retention, cases)
    purged = sweeper.run_once()
    assert purged == 1
    assert store.get("s_old_free") is None
    assert store.get("s_old_pinned") is not None
