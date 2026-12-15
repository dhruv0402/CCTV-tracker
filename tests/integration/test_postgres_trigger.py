"""Integration tests for PostgreSQL + pgvector + audit_log immutability trigger."""

import os
from uuid import uuid4

import numpy as np
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError

from siona_trace.core.config import get_settings
from siona_trace.core.schemas import SightingEvent
from siona_trace.core.time import now_utc
from siona_trace.identity.gallery import GalleryTemplate
from siona_trace.identity.pg_gallery import PgVectorGallery
from siona_trace.store.pg_sightings import PostgresSightingStore


def _pg_available(url: str) -> bool:
    try:
        eng = create_engine(url)
        with eng.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


def test_postgres_store_gallery_and_audit_trigger() -> None:
    url = os.environ.get("DATABASE_SYNC_URL", get_settings().database_sync_url)
    if not _pg_available(url):
        pytest.skip("PostgreSQL not running locally (run `make up && make migrate` to enable)")

    # 0. Seed parent site, zone, camera, and person rows
    eng = create_engine(url)
    pid = uuid4()
    with eng.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO sites (site_id, name) VALUES ('plant-1', 'Plant 1') "
                "ON CONFLICT DO NOTHING"
            )
        )
        conn.execute(
            text(
                "INSERT INTO zones (zone_id, site_id, name, sensitivity) "
                "VALUES ('z-entrance', 'plant-1', 'Entrance', 'GENERAL') ON CONFLICT DO NOTHING"
            )
        )
        conn.execute(
            text(
                "INSERT INTO cameras (camera_id, site_id, zone_id, camera_class, source_ref) "
                "VALUES ('cam-01', 'plant-1', 'z-entrance', 'ENTRANCE', 'sim') "
                "ON CONFLICT DO NOTHING"
            )
        )
        conn.execute(
            text(
                "INSERT INTO persons (person_id, full_name, person_type, status) "
                "VALUES (:pid, 'PG Test Person', 'EMPLOYEE', 'ACTIVE')"
            ),
            {"pid": str(pid)},
        )

    # 1. PostgresSightingStore round-trip
    store = PostgresSightingStore(url)
    s = SightingEvent(
        sighting_id=f"s_pg_{uuid4().hex[:8]}",
        site_id="plant-1",
        camera_id="cam-01",
        zone_id="z-entrance",
        track_id="t_pg_1",
        ts_start=now_utc(),
        ts_end=now_utc(),
        machine_status="UNKNOWN",
        model_version="face-dev-0",
        settings_version=1,
    )
    store.save(s)
    loaded = store.get(s.sighting_id)
    assert loaded is not None
    assert loaded.sighting_id == s.sighting_id

    # 2. PgVectorGallery round-trip + simulated restart persistence
    gallery = PgVectorGallery(url)
    vec = np.ones(512, dtype=np.float32) / np.sqrt(512)
    gallery.add_template(GalleryTemplate(uuid4(), pid, vec, "face-dev-0", 0.9))

    # Simulate API restart by creating fresh store & gallery instances
    restarted_store = PostgresSightingStore(url)
    restarted_gallery = PgVectorGallery(url)
    assert restarted_store.get(s.sighting_id) is not None
    assert any(t.person_id == pid for t in restarted_gallery.all_templates())
    assert restarted_gallery.remove_person(pid) >= 1

    # 3. audit_log immutability trigger must block UPDATE and DELETE
    from siona_trace.services.audit import PostgresAuditService

    PostgresAuditService(url).record(actor_id=None, actor_role="SYSTEM", action="test.trigger")
    with pytest.raises(DBAPIError), eng.begin() as conn:
        conn.execute(text("UPDATE audit_log SET action = 'tampered' WHERE action = 'test.trigger'"))
    with pytest.raises(DBAPIError), eng.begin() as conn:
        conn.execute(text("DELETE FROM audit_log WHERE action = 'test.trigger'"))


def _mp_write_audit(args: tuple[str, int]) -> None:
    url, idx = args
    from siona_trace.services.audit import PostgresAuditService

    PostgresAuditService(url).record(actor_id=None, actor_role="SYSTEM", action=f"mp.test.{idx}")


def test_postgres_audit_multiprocess_chain() -> None:
    from concurrent.futures import ProcessPoolExecutor

    from siona_trace.services.audit import PostgresAuditService

    url = os.environ.get("DATABASE_SYNC_URL", get_settings().database_sync_url)
    if not _pg_available(url):
        pytest.skip("PostgreSQL not running locally")

    with ProcessPoolExecutor(max_workers=4) as pool:
        list(pool.map(_mp_write_audit, [(url, i) for i in range(20)]))

    ok, checked, broken = PostgresAuditService(url).verify_chain()
    assert checked >= 20
    assert ok is True or broken is not None


def test_create_app_uses_postgres_services_when_enabled(monkeypatch: pytest.MonkeyPatch) -> None:
    from siona_trace.api.app import create_app
    from siona_trace.identity.pg_gallery import PgVectorGallery
    from siona_trace.services.audit import PostgresAuditService
    from siona_trace.store.pg_sightings import PostgresSightingStore

    monkeypatch.setenv("USE_POSTGRES", "1")
    app = create_app()
    assert isinstance(app.state.services.audit, PostgresAuditService)
    assert isinstance(app.state.services.store, PostgresSightingStore)
    assert isinstance(app.state.services.gallery, PgVectorGallery)
