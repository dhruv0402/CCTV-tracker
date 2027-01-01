from __future__ import annotations

from datetime import timedelta

from fastapi.testclient import TestClient

from siona_trace.api.app import create_app
from siona_trace.core.schemas import SightingEvent
from siona_trace.core.time import now_utc


def test_enrolment_consent_and_case_evidence_export_routes(biometric_demo: None) -> None:
    app = create_app()
    svc = app.state.services
    svc.auth.register_user(username="eo", password="pw-long-enough", role="ENROLMENT_OFFICER")
    svc.auth.register_user(username="inv", password="pw-long-enough", role="INVESTIGATOR")
    svc.auth.register_user(username="app1", password="pw-long-enough", role="APPROVER")
    eo_tok = svc.auth.authenticate("eo", "pw-long-enough", "")
    inv_tok = svc.auth.authenticate("inv", "pw-long-enough", "")
    app_tok = svc.auth.authenticate("app1", "pw-long-enough", "")

    client = TestClient(app)
    r_enr = client.post(
        "/v1/enrolments",
        json={"full_name": "Alice Test", "person_type": "EMPLOYEE"},
        headers={"Authorization": f"Bearer {eo_tok}"},
    )
    assert r_enr.status_code == 200
    pid = r_enr.json()["person_id"]

    r_con = client.post(
        f"/v1/enrolments/{pid}/consent",
        headers={"Authorization": f"Bearer {eo_tok}"},
    )
    assert r_con.status_code == 200

    t0 = now_utc()
    svc.store.save(
        SightingEvent(
            sighting_id="s_exp_1",
            site_id="plant-1",
            camera_id="cam-01",
            zone_id="z-stores",
            track_id="t1",
            ts_start=t0,
            ts_end=t0,
            machine_status="UNKNOWN",
            model_version="m",
            settings_version=1,
        )
    )
    r_case = client.post(
        "/v1/cases",
        json={
            "site_id": "plant-1",
            "reason": "Test export",
            "window_start": (t0 - timedelta(hours=1)).isoformat(),
            "window_end": (t0 + timedelta(hours=1)).isoformat(),
            "scope_zone_ids": ["z-stores"],
        },
        headers={"Authorization": f"Bearer {inv_tok}"},
    )
    assert r_case.status_code == 200
    cid = r_case.json()["case_id"]

    assert (
        client.post(
            f"/v1/cases/{cid}/submit", headers={"Authorization": f"Bearer {inv_tok}"}
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/v1/cases/{cid}/decision",
            json={"decision": "APPROVE"},
            headers={"Authorization": f"Bearer {app_tok}"},
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/v1/cases/{cid}/evidence?sighting_id=s_exp_1",
            headers={"Authorization": f"Bearer {inv_tok}"},
        ).status_code
        == 200
    )
    r_exp = client.post(
        f"/v1/cases/{cid}/export",
        headers={"Authorization": f"Bearer {inv_tok}"},
    )
    assert r_exp.status_code == 200
    assert r_exp.json()["includes_unverified"] is True
