from __future__ import annotations

from datetime import timedelta

from fastapi.testclient import TestClient

from siona_trace.api.app import create_app
from siona_trace.core.schemas import SightingEvent
from siona_trace.core.time import now_utc


def test_cross_site_pin_and_export_forbidden() -> None:
    app = create_app()
    svc = app.state.services
    svc.auth.register_user(
        username="inv_a",
        password="pw-long-enough",
        role="INVESTIGATOR",
        site_scope=["plant-1"],
    )
    svc.auth.register_user(
        username="inv_b",
        password="pw-long-enough",
        role="INVESTIGATOR",
        site_scope=["plant-2"],
    )
    tok_a = svc.auth.authenticate("inv_a", "pw-long-enough", "")
    tok_b = svc.auth.authenticate("inv_b", "pw-long-enough", "")

    t0 = now_utc()
    svc.store.save(
        SightingEvent(
            sighting_id="s_site_1",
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

    client = TestClient(app)
    r_case = client.post(
        "/v1/cases",
        json={
            "site_id": "plant-1",
            "reason": "Site scope test",
            "window_start": (t0 - timedelta(hours=1)).isoformat(),
            "window_end": (t0 + timedelta(hours=1)).isoformat(),
            "scope_zone_ids": ["z-stores"],
        },
        headers={"Authorization": f"Bearer {tok_a}"},
    )
    assert r_case.status_code == 200
    cid = r_case.json()["case_id"]

    # Investigator scoped only to plant-2 must get 403 on plant-1 case pin & export
    assert (
        client.post(
            f"/v1/cases/{cid}/evidence?sighting_id=s_site_1",
            headers={"Authorization": f"Bearer {tok_b}"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/v1/cases/{cid}/export",
            headers={"Authorization": f"Bearer {tok_b}"},
        ).status_code
        == 403
    )

    # Listing cases must not leak plant-1 cases to plant-2 investigator
    r_list_b = client.get("/v1/cases", headers={"Authorization": f"Bearer {tok_b}"})
    assert r_list_b.status_code == 200
    assert r_list_b.json()["items"] == []

    # Creating a case for plant-1 by plant-2 investigator must be 403
    assert (
        client.post(
            "/v1/cases",
            json={
                "site_id": "plant-1",
                "reason": "Cross-site create",
                "window_start": (t0 - timedelta(hours=1)).isoformat(),
                "window_end": (t0 + timedelta(hours=1)).isoformat(),
                "scope_zone_ids": ["z-stores"],
            },
            headers={"Authorization": f"Bearer {tok_b}"},
        ).status_code
        == 403
    )

    # Pinning a sighting from plant-2 onto a plant-1 case must be 403
    svc.store.save(
        SightingEvent(
            sighting_id="s_site_2",
            site_id="plant-2",
            camera_id="cam-02",
            zone_id="z-stores",
            track_id="t2",
            ts_start=t0,
            ts_end=t0,
            machine_status="UNKNOWN",
            model_version="m",
            settings_version=1,
        )
    )
    assert (
        client.post(
            f"/v1/cases/{cid}/evidence?sighting_id=s_site_2",
            headers={"Authorization": f"Bearer {tok_a}"},
        ).status_code
        == 403
    )
