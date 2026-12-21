from __future__ import annotations

from datetime import UTC, datetime, timedelta

from siona_trace.ingest.pacs import PacsNormalizer, PerDoorWindow


def test_pacs_normalizer_idempotency_and_mapping() -> None:
    norm = PacsNormalizer(site_id="plant-1")
    ts = datetime(2026, 12, 21, 10, 0, 0, tzinfo=UTC)

    ev1 = norm.normalize(
        panel_id="panel-a",
        event_seq_id="101",
        door_id="door-stores",
        employee_code="E-1001",
        ts=ts,
        raw_result="ACCESS_GRANTED",
    )
    assert ev1 is not None
    assert ev1.result == "GRANTED"

    # Duplicate must be suppressed
    dup = norm.normalize(
        panel_id="panel-a",
        event_seq_id="101",
        door_id="door-stores",
        employee_code="E-1001",
        ts=ts,
        raw_result="ACCESS_GRANTED",
    )
    assert dup is None

    ev2 = norm.normalize(
        panel_id="panel-a",
        event_seq_id="102",
        door_id="door-stores",
        employee_code="E-1002",
        ts=ts,
        raw_result="DOOR_FORCED",
    )
    assert ev2 is not None
    assert ev2.result == "DENIED"


def test_per_door_asymmetric_window() -> None:
    w = PerDoorWindow(before_s=3.0, after_s=5.0)
    t0 = datetime(2026, 12, 21, 10, 0, 10, tzinfo=UTC)
    assert w.matches(t0 - timedelta(seconds=3), t0) is True
    assert w.matches(t0 - timedelta(seconds=4), t0) is False
    assert w.matches(t0 + timedelta(seconds=5), t0) is True
    assert w.matches(t0 + timedelta(seconds=6), t0) is False
