from __future__ import annotations

from datetime import timedelta
from uuid import uuid4

from siona_trace.core.schemas import DoorEvent, SightingEvent
from siona_trace.core.time import now_utc
from siona_trace.identity.door_fusion import fuse_door_events


def test_door_fusion_no_matching_swipe_and_denied_then_entered() -> None:
    p1, p2 = uuid4(), uuid4()
    t0 = now_utc()
    door_map = {"door-stores": {"cam-stores"}}
    emp_map = {"E-1": p1, "E-2": p2}

    # Tailgating (INC-001): p1 seen at controlled door with no own granted swipe
    s1 = SightingEvent(
        sighting_id="s_tg_1",
        site_id="plant-1",
        camera_id="cam-stores",
        zone_id="z-stores",
        track_id="t1",
        ts_start=t0,
        ts_end=t0,
        person_id=p1,
        machine_status="REVIEW_CANDIDATE",
        match_score=0.4,
        model_version="m",
        settings_version=1,
    )
    out1 = fuse_door_events(s1, [], emp_map, door_to_camera_ids=door_map)
    assert out1.flag_conflict is True
    assert "no_matching_swipe" in out1.evidence

    # Denied then entered (INC-002): p1 denied at door-stores within window
    ev_denied = DoorEvent(
        event_id="d1",
        site_id="plant-1",
        door_id="door-stores",
        employee_code="E-1",
        ts=t0 - timedelta(seconds=2),
        result="DENIED",
    )
    out2 = fuse_door_events(s1, [ev_denied], emp_map, door_to_camera_ids=door_map)
    assert out2.flag_conflict is True
    assert "denied_then_entered" in out2.evidence
