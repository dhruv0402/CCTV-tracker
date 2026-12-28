from __future__ import annotations

from fastapi.testclient import TestClient

from siona_trace.api.app import create_app


def test_security_headers_include_csp() -> None:
    app = create_app()
    client = TestClient(app)
    r = client.get("/v1/health")
    assert r.status_code == 200
    assert "default-src 'self'" in r.headers["Content-Security-Policy"]
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["X-Frame-Options"] == "DENY"


def test_login_rate_limit_returns_429() -> None:
    app = create_app()
    client = TestClient(app)
    statuses = [
        client.post(
            "/v1/auth/login",
            json={"username": "nobody", "password": "wrong-password"},
        ).status_code
        for _ in range(11)
    ]
    assert statuses[-1] == 429
