"""E2E incident tests (INC-001 to INC-005) using sim/output/."""

from pathlib import Path

import pyotp
import pytest
from fastapi.testclient import TestClient
from scripts.replay_mock import replay_to_store
from scripts.seed_from_sim import load_sim_world

from siona_trace.api.app import create_app


def test_incidents_e2e_replay_and_invariants(
    monkeypatch: pytest.MonkeyPatch, biometric_demo: None
) -> None:
    sim_dir = Path("tests/fixtures/sim_small")
    world = load_sim_world(sim_dir)
    app = create_app()
    svc = app.state.services

    # 1. ENV=production must refuse mock replay
    monkeypatch.setenv("ENV", "production")
    with pytest.raises(RuntimeError):
        replay_to_store(sim_dir, svc.store, world)
    monkeypatch.delenv("ENV", raising=False)

    # 2. Replay day
    stored, dropped = replay_to_store(sim_dir, svc.store, world, instant=True)
    assert stored > 0
    assert dropped >= 0  # INC-003: excluded-zone camera sightings never stored

    # 3. API health reports simulated_data=True
    client = TestClient(app)
    h = client.get("/v1/health")
    assert h.status_code == 200
    assert h.json()["simulated_data"] is True

    # 4. INC-003: zero stored sightings in excluded zones
    all_sightings = svc.store.list_all(limit=5000)
    for s in all_sightings:
        assert s.zone_id not in world.excluded_zones
        assert s.model_version == "mock-0"
        # INC-005: never auto-verified
        assert s.verification_state == "UNVERIFIED"

    # 5. INC-004: any sighting with UNKNOWN has no person_id
    unknowns = [s for s in all_sightings if s.machine_status == "UNKNOWN"]
    assert len(unknowns) > 0
    assert all(u.person_id is None for u in unknowns)

    # 6. Operator reviews a sighting via API
    op_sec = pyotp.random_base32()
    svc.auth.register_user(
        username="op1", password="pw-long-enough", role="OPERATOR", totp_secret=op_sec
    )
    op_tok = svc.auth.authenticate("op1", "pw-long-enough", pyotp.TOTP(op_sec).now())
    q = client.get("/v1/review/queue", headers={"Authorization": f"Bearer {op_tok}"})
    assert q.status_code == 200
    assert len(q.json()["items"]) > 0
