"""Mandatory security & privacy invariant tests (07_TEST_AND_EVAL_PLAN.md Section 2)."""

import hashlib
from datetime import timedelta
from uuid import uuid4

import numpy as np
import pyotp
from fastapi.testclient import TestClient

from siona_trace.api.app import create_app
from siona_trace.core.ids import new_id
from siona_trace.core.logging import scrub_pii
from siona_trace.core.schemas import SightingEvent, Tracklet, TrackletFace
from siona_trace.core.time import now_utc
from siona_trace.identity.gallery import GalleryTemplate, InMemoryGallery
from siona_trace.identity.matcher import Matcher, Thresholds
from siona_trace.ingest.interfaces import SampledFrame
from siona_trace.ingest.zone_filter import filter_excluded_zones
from siona_trace.services.alerts import AlertService
from siona_trace.services.audit import AuditService
from siona_trace.services.export import ExportService


def test_invariant_1_matcher_never_sets_verified() -> None:
    g = InMemoryGallery()
    pid = uuid4()
    vec = np.ones(512, dtype=np.float32) / np.sqrt(512)
    g.add_template(GalleryTemplate(uuid4(), pid, vec, "face-dev-0", 0.95))
    trk = Tracklet(
        track_id=new_id("t"),
        camera_id="cam-01",
        ts_start=now_utc(),
        ts_end=now_utc(),
        faces=[TrackletFace(quality=0.95, embedding_ref="m", crop_ref="c")],
    )
    s = Matcher(g).match_tracklet(
        trk, [vec], site_id="plant-1", zone_id="z-1", thresholds=Thresholds()
    )
    assert s.verification_state == "UNVERIFIED"


def test_invariant_2_and_7_case_scope_and_no_embeddings_in_api(biometric_demo: None) -> None:
    app = create_app()
    svc = app.state.services
    sec = pyotp.random_base32()
    svc.auth.register_user(
        username="inv1", password="pw-long-enough", role="INVESTIGATOR", totp_secret=sec
    )
    tok = svc.auth.authenticate("inv1", "pw-long-enough", pyotp.TOTP(sec).now())
    client = TestClient(app)

    # Unapproved case -> 403
    now = now_utc()
    c = svc.cases.create_case(
        site_id="plant-1",
        opened_by=uuid4(),
        actor_role="INVESTIGATOR",
        reason="Audit test",
        window_start=now - timedelta(hours=1),
        window_end=now + timedelta(hours=1),
    )
    r = client.get(f"/v1/cases/{c.case_id}/movements", headers={"Authorization": f"Bearer {tok}"})
    assert r.status_code == 403
    assert "embedding" not in r.text


def test_invariant_4_excluded_zone_drops_frames() -> None:
    img = np.zeros((10, 10, 3), dtype=np.uint8)
    frames = iter([SampledFrame("f1", "cam-excl", "plant-1", "z-restroom", now_utc(), img)])
    assert list(filter_excluded_zones(frames, {"z-restroom"})) == []


def test_invariant_5_and_6_audit_tamper_and_log_scrub() -> None:
    audit = AuditService()
    audit.record(actor_id=uuid4(), actor_role="ADMIN", action="admin.test")
    audit._rows[0].action = "tampered"
    ok, _, broken = audit.verify_chain()
    assert not ok and broken == 1

    scrubbed = scrub_pii(None, "info", {"full_name": "Alice", "embedding": [1.0], "raw": b"123"})
    assert scrubbed["full_name"] == "[REDACTED]"
    assert scrubbed["embedding"] == "[REDACTED]"
    assert scrubbed["raw"] == "[REDACTED_BYTES]"


def test_invariant_9_and_10_export_hash_and_candidate_wording() -> None:
    alert = AlertService({"z-vault"}, {"z-vault": set()}).evaluate(
        SightingEvent(
            sighting_id="s_1",
            site_id="plant-1",
            camera_id="cam-9",
            zone_id="z-vault",
            track_id="t_1",
            ts_start=now_utc(),
            ts_end=now_utc(),
            person_id=uuid4(),
            machine_status="HIGH_CANDIDATE",
            match_score=0.88,
            model_version="face-dev-0",
            settings_version=1,
        )
    )
    assert alert is not None and "candidate" in alert.message.lower()

    pkg = ExportService(
        create_app().state.services.store, AuditService(), "k"
    ).export_case_evidence(
        case_id=uuid4(), sighting_ids=[], exported_by=uuid4(), actor_role="INVESTIGATOR"
    )
    assert hashlib.sha256(pkg.manifest_json.encode()).hexdigest() == pkg.manifest_sha256


def test_production_blocks_internal_ingest_and_requires_totp(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    from siona_trace.core.config import get_settings

    monkeypatch.setenv("ENV", "production")
    monkeypatch.setenv("JWT_SECRET", "prod-test-secret-key-at-least-32-chars-long")
    monkeypatch.setenv("EXPORT_SIGNING_SEED_B64", "prod-export-seed-at-least-32-chars")
    monkeypatch.setenv("ENVELOPE_KEY_B64", "AQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQE=")
    monkeypatch.setenv("MINIO_SECRET_KEY", "prod-minio-secret-key")
    monkeypatch.setenv(
        "DATABASE_URL", "postgresql+asyncpg://siona:prod_pw@localhost:5433/siona_trace"
    )
    monkeypatch.setenv(
        "DATABASE_SYNC_URL", "postgresql+psycopg2://siona:prod_pw@localhost:5433/siona_trace"
    )
    get_settings.cache_clear()
    try:
        app = create_app()
    finally:
        get_settings.cache_clear()
    svc = app.state.services
    svc.auth._user_repo = None  # unit test runs without a live Postgres instance
    sec = pyotp.random_base32()
    svc.auth.register_user(
        username="prod_op", password="pw-long-enough", role="OPERATOR", totp_secret=sec
    )
    # Production must reject empty/invalid TOTP
    import pytest

    from siona_trace.core.errors import ForbiddenError

    with pytest.raises(ForbiddenError):
        svc.auth.authenticate("prod_op", "pw-long-enough", "")

    # Production must block /v1/internal/sightings
    client = TestClient(app)
    s = SightingEvent(
        sighting_id="s_prod_test",
        site_id="plant-1",
        camera_id="cam-01",
        zone_id="z-1",
        track_id="t_1",
        ts_start=now_utc(),
        ts_end=now_utc(),
        machine_status="UNKNOWN",
        model_version="face-dev-0",
        settings_version=1,
    )
    r = client.post("/v1/internal/sightings", json=s.model_dump(mode="json"))
    assert r.status_code == 404


def test_production_rejects_default_secrets(monkeypatch) -> None:
    import pytest

    from siona_trace.api.app import create_app
    from siona_trace.core.config import get_settings

    monkeypatch.setenv("ENV", "production")
    get_settings.cache_clear()
    try:
        with pytest.raises(ValueError):
            create_app()
    finally:
        monkeypatch.delenv("ENV", raising=False)
        get_settings.cache_clear()
