from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from siona_trace.api.app import create_app
from siona_trace.core.time import now_utc


def test_default_profile_is_non_biometric() -> None:
    client = TestClient(create_app())
    assert client.get("/v1/health").json()["camera_mode"] == "warehouse"
    paths = client.get("/openapi.json").json()["paths"]
    assert "/v1/persons/{person_id}/reference" not in paths
    assert "/v1/internal/sightings" not in paths
    assert "/v1/cases/{case_id}/export" not in paths


def test_authorized_team_can_review_a_synthetic_camera_event() -> None:
    app = create_app()
    client = TestClient(app)
    auth = app.state.services.auth
    headers = {}
    for role in ("ADMIN", "INVESTIGATOR", "APPROVER"):
        auth.register_user(username=role, password="test-password-only", role=role)
        response = client.post(
            "/v1/auth/login", json={"username": role, "password": "test-password-only"}
        )
        headers[role] = {"Authorization": f"Bearer {response.json()['access_token']}"}
    now = now_utc()
    payload = {
        "site_id": "plant-1",
        "camera_id": "cam-1",
        "zone_id": "loading-bay",
        "ts_start": now.isoformat(),
        "ts_end": (now + timedelta(minutes=10)).isoformat(),
        "event_type": "PACKAGE_CANDIDATE",
    }
    event = client.post("/v1/camera-events", headers=headers["ADMIN"], json=payload)
    assert event.status_code == 201
    replay = client.post("/v1/camera-events", headers=headers["ADMIN"], json=payload)
    assert replay.status_code == 201
    assert replay.json() == event.json()
    case = client.post(
        "/v1/cases",
        headers=headers["INVESTIGATOR"],
        json={
            "site_id": "plant-1",
            "reason": "Synthetic shipment review",
            "window_start": (now - timedelta(minutes=5)).isoformat(),
            "window_end": (now + timedelta(minutes=5)).isoformat(),
            "scope_zone_ids": ["loading-bay"],
        },
    )
    assert case.status_code == 200
    path = f"/v1/cases/{case.json()['case_id']}"
    assert client.post(f"{path}/submit", headers=headers["INVESTIGATOR"]).status_code == 200
    assert (
        client.post(
            f"{path}/decision", headers=headers["APPROVER"], json={"decision": "APPROVE"}
        ).status_code
        == 200
    )
    result = client.get(f"{path}/timeline", headers=headers["INVESTIGATOR"])
    assert result.status_code == 200
    assert result.json()["items"] == [
        {
            "event_id": event.json()["event_id"],
            "camera_id": "cam-1",
            "zone_id": "loading-bay",
            "ts_start": now.isoformat(),
            "ts_end": (now + timedelta(minutes=5)).isoformat(),
            "event_type": "PACKAGE_CANDIDATE",
        }
    ]


def test_authentication_is_bound_to_the_app_instance() -> None:
    app = create_app()
    auth = app.state.services.auth
    auth.register_user(
        username="test-investigator", password="test-password-only", role="INVESTIGATOR"
    )
    client = TestClient(app)
    token = client.post(
        "/v1/auth/login",
        json={"username": "test-investigator", "password": "test-password-only"},
    ).json()["access_token"]
    create_app()  # Independent application must not change the first app's sign-in.
    session = client.get("/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert session.status_code == 200
    assert session.headers["Cache-Control"] == "no-store"
    assert session.json()["site_scope"] == ["plant-1"]


def test_session_reflects_current_server_side_access() -> None:
    app = create_app()
    auth = app.state.services.auth
    account = auth.register_user(
        username="test-staff", password="test-password-only", role="INVESTIGATOR"
    )
    token = auth.authenticate("test-staff", "test-password-only", "")
    account.role = "AUDITOR"
    account.site_scope = []
    me = TestClient(app).get("/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json() == {"username": "test-staff", "role": "AUDITOR", "site_scope": []}


def test_warehouse_ingest_rejects_unknown_fields_without_echoing_them() -> None:
    app = create_app()
    auth = app.state.services.auth
    auth.register_user(username="demo-admin", password="test-password-only", role="ADMIN")
    token = auth.authenticate("demo-admin", "test-password-only", "")
    now = now_utc().isoformat()
    response = TestClient(app).post(
        "/v1/camera-events",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "site_id": "plant-1",
            "camera_id": "cam-1",
            "zone_id": "loading-bay",
            "ts_start": now,
            "ts_end": now,
            "event_type": "MOTION",
            "unexpected_field": "synthetic-unexpected-value",
        },
    )
    assert response.status_code == 422
    assert response.json() == {"detail": "Request validation failed"}
    assert app.state.services.store.list_all() == []


def test_biometric_demo_cannot_start_in_staging(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CAMERA_MODE", "biometric_demo")
    monkeypatch.setenv("ENV", "staging")
    with pytest.raises(ValueError, match="only in development"):
        create_app()
