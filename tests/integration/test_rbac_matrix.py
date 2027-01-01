"""Parametrised RBAC matrix test covering every role x endpoint cell in 04_DATA_AND_API_SPEC."""

from uuid import uuid4

import pyotp
import pytest
from fastapi.testclient import TestClient

from siona_trace.api.app import create_app
from siona_trace.api.auth import Role

ROLES: list[Role] = [
    "ADMIN",
    "ENROLMENT_OFFICER",
    "OPERATOR",
    "INVESTIGATOR",
    "APPROVER",
    "AUDITOR",
]


@pytest.mark.parametrize("role", ROLES)
def test_rbac_matrix_enforced_server_side(role: Role, biometric_demo: None) -> None:
    app = create_app()
    auth = app.state.services.auth
    secret = pyotp.random_base32()
    auth.register_user(
        username=f"user_{role}",
        password="strong-password-123",
        role=role,
        totp_secret=secret,
    )
    token = auth.authenticate(f"user_{role}", "strong-password-123", pyotp.TOTP(secret).now())
    headers = {"Authorization": f"Bearer {token}"}
    client = TestClient(app)

    # 1. Admin thresholds: ADMIN only
    r_admin = client.put("/v1/admin/thresholds", headers=headers)
    assert r_admin.status_code == (200 if role == "ADMIN" else 403)

    # 2. Enrolment: ENROLMENT_OFFICER only
    r_enrol = client.post(
        "/v1/enrolments",
        json={"full_name": "Synthetic User", "person_type": "EMPLOYEE"},
        headers=headers,
    )
    assert r_enrol.status_code == (200 if role == "ENROLMENT_OFFICER" else 403)

    # 3. Review queue: OPERATOR only
    r_queue = client.get("/v1/review/queue", headers=headers)
    assert r_queue.status_code == (200 if role == "OPERATOR" else 403)

    # 4. Audit: AUDITOR only
    r_audit = client.get("/v1/audit", headers=headers)
    assert r_audit.status_code == (200 if role == "AUDITOR" else 403)

    # 5. Movement search: INVESTIGATOR or APPROVER (404 for unknown case, 403 for others)
    r_move = client.get(f"/v1/cases/{uuid4()}/movements", headers=headers)
    if role in ("INVESTIGATOR", "APPROVER"):
        assert r_move.status_code == 404
    else:
        assert r_move.status_code == 403


def test_all_v1_routes_require_auth_except_allowlist() -> None:
    app = create_app()
    client = TestClient(app)
    allowlist = {"/v1/health", "/v1/auth/login", "/v1/internal/sightings"}
    for path, operations in app.openapi()["paths"].items():
        if not path.startswith("/v1/") or path in allowlist:
            continue
        methods = {method.upper() for method in operations}
        for method in methods:
            if method in ("GET", "POST", "PUT", "DELETE"):
                url = (
                    path.replace("{person_id}", str(uuid4()))
                    .replace("{sighting_id}", "s_1")
                    .replace("{case_id}", str(uuid4()))
                )
                resp = client.request(method, url)
                assert resp.status_code in (401, 422), (
                    f"{method} {path} returned {resp.status_code}"
                )
