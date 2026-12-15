"""Unit tests for siona_trace.core."""

from datetime import UTC
from uuid import uuid4

import pytest

from siona_trace.core.config import Settings
from siona_trace.core.errors import CaseNotApprovedError
from siona_trace.core.ids import new_id
from siona_trace.core.logging import scrub_pii
from siona_trace.core.schemas import DoorEvent, SightingEvent
from siona_trace.core.time import now_ist, now_utc, to_ist, to_utc


def test_settings_defaults() -> None:
    s = Settings()
    assert s.site_id == "plant-1"
    assert s.env == "development"


def test_new_id_prefix() -> None:
    sid = new_id("s")
    assert sid.startswith("s_")
    assert len(sid) > 10


def test_time_helpers() -> None:
    utc_dt = now_utc()
    assert utc_dt.tzinfo == UTC
    ist_dt = to_ist(utc_dt)
    assert str(ist_dt.tzinfo) == "Asia/Kolkata"
    assert to_utc(now_ist()).tzinfo == UTC

    with pytest.raises(ValueError):
        to_utc(utc_dt.replace(tzinfo=None))


def test_scrub_pii() -> None:
    event = {
        "event": "test",
        "person_id": str(uuid4()),
        "full_name": "Should Be Redacted",
        "embedding": [0.1, 0.2],
        "raw_payload": b"\x89PNG",
    }
    cleaned = scrub_pii(None, "info", event)
    assert cleaned["full_name"] == "[REDACTED]"
    assert cleaned["embedding"] == "[REDACTED]"
    assert cleaned["raw_payload"] == "[REDACTED_BYTES]"
    assert cleaned["event"] == "test"


def test_error_payload() -> None:
    err = CaseNotApprovedError("Case is in DRAFT")
    payload = err.to_payload("req_123")
    assert payload == {
        "error": {
            "code": "CASE_NOT_APPROVED",
            "message": "Case is in DRAFT",
            "request_id": "req_123",
        }
    }


def test_schemas_roundtrip() -> None:
    now = now_utc()
    sighting = SightingEvent(
        sighting_id=new_id("s"),
        site_id="plant-1",
        camera_id="cam-01",
        zone_id="z-entrance",
        track_id=new_id("t"),
        ts_start=now,
        ts_end=now,
        machine_status="REVIEW_CANDIDATE",
        match_score=0.65,
        runner_up_score=0.40,
        face_quality=0.81,
        model_version="face-dev-0",
        settings_version=1,
    )
    assert sighting.verification_state == "UNVERIFIED"
    door = DoorEvent(
        door_id="door-1",
        site_id="plant-1",
        employee_code="E-1001",
        ts=now,
        result="GRANTED",
    )
    assert door.result == "GRANTED"
