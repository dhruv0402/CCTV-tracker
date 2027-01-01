from __future__ import annotations

from datetime import timedelta
from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from siona_trace.api.app import create_app
from siona_trace.api.auth import AuthenticatedUser
from siona_trace.core.schemas import SightingEvent
from siona_trace.core.time import now_utc


def test_cross_site_pin_and_export_forbidden(biometric_demo: None) -> None:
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


@pytest.mark.parametrize(
    ("method", "suffix"),
    [
        ("post", "/evidence"),
        ("post", "/export"),
        ("post", "/submit"),
        ("post", "/decision"),
        ("get", "/movements"),
        ("post", "/verdict"),
        ("post", "/verdict/signoff"),
    ],
)
def test_case_operations_share_the_site_access_policy(
    method: str, suffix: str, biometric_demo: None
) -> None:
    app = create_app()
    path = f"/v1/cases/{{case_id}}{suffix}"
    routes = [
        child
        for route in app.routes
        for child in getattr(getattr(route, "original_router", None), "routes", [route])
    ]
    route = next(
        route
        for route in routes
        if isinstance(route, APIRoute) and route.path == path and method.upper() in route.methods
    )
    gate = next(dep.call for dep in route.dependant.dependencies if dep.name == "access")
    assert gate is not None

    actor = AuthenticatedUser(uuid4(), "test-user", "INVESTIGATOR", ["plant-1"])
    now = now_utc()
    case = app.state.services.cases.create_case(
        site_id="plant-1",
        opened_by=actor.user_id,
        actor_role=actor.role,
        reason="Synthetic case",
        window_start=now,
        window_end=now + timedelta(minutes=10),
    )

    # Exercise only the authorization dependency; no protected operation runs.
    assert gate(case.case_id, actor) == (actor, case)
    unscoped = AuthenticatedUser(uuid4(), "test-unscoped", actor.role, [])
    with pytest.raises(HTTPException) as denied:
        gate(case.case_id, unscoped)
    assert denied.value.status_code == 403

    operation = app.openapi()["paths"][path][method]
    assert operation["responses"]["403"]["description"] == "Case access denied"
