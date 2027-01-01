from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from scripts.replay_mock import replay_to_store

from siona_trace.api.app import create_app
from siona_trace.core.errors import CaseNotApprovedError, OutOfScopeError
from siona_trace.core.schemas import SightingEvent
from siona_trace.core.time import now_utc
from siona_trace.services.audit import AuditService
from siona_trace.services.cases import CaseService
from siona_trace.services.review import ReviewService
from siona_trace.store.sightings import InMemorySightingStore


def test_replay_drops_excluded_zones(tmp_path: Path) -> None:
    sim_dir = tmp_path / "sim"
    sim_dir.mkdir()
    (sim_dir / "mock_sightings.jsonl").write_text(
        json.dumps(
            {
                "sighting_id": "s_ex_1",
                "site_id": "plant-1",
                "camera_id": "cam-05",
                "zone_id": "z-restroom",
                "track_id": "t_1",
                "ts_start": now_utc().isoformat(),
                "ts_end": now_utc().isoformat(),
                "machine_status": "UNKNOWN",
                "model_version": "face-dev-0",
                "settings_version": 1,
            }
        )
        + "\n"
    )
    (sim_dir / "door_events.csv").write_text("event_id,person_id,door_id,ts,result\n")
    world = SimpleNamespace(
        site_id="plant-1",
        excluded_zones={"z-restroom"},
        employee_code_to_pid={},
    )
    store = InMemorySightingStore()
    stored, dropped = replay_to_store(sim_dir, store, world, instant=True)  # type: ignore[arg-type]
    assert stored == 0
    assert dropped == 1
    assert store.get("s_ex_1") is None


def test_case_scope_intersection_two_approver_and_expiry() -> None:
    store = InMemorySightingStore()
    audit = AuditService()
    cases = CaseService(store, audit, long_window_days=7)

    p1, p2 = uuid4(), uuid4()
    t0 = now_utc()
    store.save(
        SightingEvent(
            sighting_id="s_p1_z1",
            site_id="plant-1",
            camera_id="cam-01",
            zone_id="z-1",
            track_id="t1",
            ts_start=t0,
            ts_end=t0,
            person_id=p1,
            machine_status="HIGH_CANDIDATE",
            match_score=0.8,
            model_version="m",
            settings_version=1,
        )
    )
    store.save(
        SightingEvent(
            sighting_id="s_p2_z2",
            site_id="plant-1",
            camera_id="cam-02",
            zone_id="z-2",
            track_id="t2",
            ts_start=t0,
            ts_end=t0,
            person_id=p2,
            machine_status="HIGH_CANDIDATE",
            match_score=0.8,
            model_version="m",
            settings_version=1,
        )
    )

    store.save(
        SightingEvent(
            sighting_id="s_p1_z2",
            site_id="plant-1",
            camera_id="cam-02",
            zone_id="z-2",
            track_id="t3",
            ts_start=t0,
            ts_end=t0,
            person_id=p1,
            machine_status="HIGH_CANDIDATE",
            match_score=0.8,
            model_version="m",
            settings_version=1,
        )
    )
    store.save(
        SightingEvent(
            sighting_id="s_p2_z1",
            site_id="plant-1",
            camera_id="cam-01",
            zone_id="z-1",
            track_id="t4",
            ts_start=t0,
            ts_end=t0,
            person_id=p2,
            machine_status="HIGH_CANDIDATE",
            match_score=0.8,
            model_version="m",
            settings_version=1,
        )
    )

    inv = uuid4()
    app1, app2 = uuid4(), uuid4()
    # Long window (>7 days) requires two approvers
    c = cases.create_case(
        site_id="plant-1",
        opened_by=inv,
        actor_role="INVESTIGATOR",
        reason="Long window test",
        window_start=t0 - timedelta(days=10),
        window_end=t0 + timedelta(hours=1),
        scope_person_ids=[p1],
        scope_zone_ids=["z-1"],
    )
    cases.submit_case(c.case_id, actor_id=inv, actor_role="INVESTIGATOR")
    c = cases.decide_case(c.case_id, approver_id=app1, actor_role="APPROVER", decision="APPROVE")
    assert c.status == "PENDING_APPROVAL"
    c = cases.decide_case(c.case_id, approver_id=app2, actor_role="APPROVER", decision="APPROVE")
    assert c.status == "APPROVED"

    # Unfiltered search must still intersect with scope_person_ids and scope_zone_ids
    res = cases.search_movements(c.case_id, actor_id=inv, actor_role="INVESTIGATOR")
    assert [s.sighting_id for s in res] == ["s_p1_z1"]

    # Out-of-scope person_id must raise OutOfScopeError
    with pytest.raises(OutOfScopeError):
        cases.search_movements(c.case_id, actor_id=inv, actor_role="INVESTIGATOR", person_id=p2)

    # Expired case must raise CaseNotApprovedError
    c.expires_at = now_utc() - timedelta(seconds=1)
    with pytest.raises(CaseNotApprovedError):
        cases.search_movements(c.case_id, actor_id=inv, actor_role="INVESTIGATOR")


def test_insert_if_absent_preserves_human_verdict() -> None:
    store = InMemorySightingStore()
    audit = AuditService()
    review = ReviewService(store, audit)
    pid = uuid4()
    s = SightingEvent(
        sighting_id="s_iia_1",
        site_id="plant-1",
        camera_id="cam-01",
        zone_id="z-1",
        track_id="t1",
        ts_start=now_utc(),
        ts_end=now_utc(),
        person_id=pid,
        machine_status="REVIEW_CANDIDATE",
        match_score=0.4,
        model_version="m",
        settings_version=1,
    )
    store.save(s)
    review.review(
        sighting_id="s_iia_1",
        reviewer_id=uuid4(),
        reviewer_role="OPERATOR",
        decision="CONFIRM",
    )
    # Duplicate delivery must not overwrite VERIFIED_BY_HUMAN
    store.save(s)
    got = store.get("s_iia_1")
    assert got is not None
    assert got.verification_state == "VERIFIED_BY_HUMAN"


def test_rbac_matrix_and_thumbnail_blur(biometric_demo: None) -> None:
    app = create_app()
    svc = app.state.services
    svc.auth.register_user(username="inv", password="pw-long-enough", role="INVESTIGATOR")
    svc.auth.register_user(username="aud", password="pw-long-enough", role="AUDITOR")
    svc.auth.register_user(username="op", password="pw-long-enough", role="OPERATOR")
    inv_tok = svc.auth.authenticate("inv", "pw-long-enough", "")
    aud_tok = svc.auth.authenticate("aud", "pw-long-enough", "")
    op_tok = svc.auth.authenticate("op", "pw-long-enough", "")

    svc.store.save(
        SightingEvent(
            sighting_id="s_blur_1",
            site_id="plant-1",
            camera_id="cam-01",
            zone_id="z-1",
            track_id="t1",
            ts_start=now_utc(),
            ts_end=now_utc(),
            machine_status="UNKNOWN",
            model_version="m",
            settings_version=1,
        )
    )

    client = TestClient(app)
    cid = uuid4()
    assert (
        client.post(
            f"/v1/cases/{cid}/decision",
            json={"decision": "APPROVE"},
            headers={"Authorization": f"Bearer {inv_tok}"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/v1/cases/{cid}/verdict/signoff",
            json={"decision": "APPROVE"},
            headers={"Authorization": f"Bearer {inv_tok}"},
        ).status_code
        == 403
    )
    assert (
        client.get("/v1/alerts", headers={"Authorization": f"Bearer {aud_tok}"}).status_code == 403
    )

    q = client.get("/v1/review/queue", headers={"Authorization": f"Bearer {op_tok}"})
    assert q.status_code == 200
    assert q.json()["items"][0]["blurred"] is True
