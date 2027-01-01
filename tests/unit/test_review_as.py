from __future__ import annotations

from uuid import uuid4

from fastapi.testclient import TestClient

from siona_trace.api.app import create_app
from siona_trace.core.schemas import SightingEvent
from siona_trace.core.time import now_utc


def test_review_queue_returns_candidate_and_urls_and_filters_unverified(
    biometric_demo: None,
) -> None:
    app = create_app()
    svc = app.state.services
    sec = "JBSWY3DPEHPK3PXP"
    svc.auth.register_user(
        username="op1", password="pw-long-enough", role="OPERATOR", totp_secret=sec
    )
    token = svc.auth.authenticate("op1", "pw-long-enough", "")

    pid = uuid4()
    s1 = SightingEvent(
        sighting_id="s_rev_1",
        site_id="plant-1",
        camera_id="cam-01",
        zone_id="z-1",
        track_id="t_1",
        ts_start=now_utc(),
        ts_end=now_utc(),
        person_id=pid,
        machine_status="REVIEW_CANDIDATE",
        match_score=0.41,
        thumbnail_ref="crops/s_rev_1.jpg",
        model_version="buffalo_l",
        settings_version=1,
    )
    svc.store.save(s1)

    client = TestClient(app)
    r = client.get("/v1/review/queue", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    data = r.json()
    assert len(data["items"]) == 1
    item = data["items"][0]
    assert item["person_id"] == str(pid)
    assert item["crop_url"] is not None
    assert "blurred=true" in item["crop_url"]
    assert item["reference_url"] is not None

    crop_r = client.get(item["crop_url"], headers={"Authorization": f"Bearer {token}"})
    assert crop_r.status_code == 200
    assert crop_r.headers["content-type"] == "image/jpeg"

    ref_r = client.get(item["reference_url"], headers={"Authorization": f"Bearer {token}"})
    assert ref_r.status_code == 404  # no gallery template yet


def test_review_compare_and_set_conflict() -> None:
    import pytest

    from siona_trace.core.errors import ConflictError

    app = create_app()
    svc = app.state.services
    pid = uuid4()
    s1 = SightingEvent(
        sighting_id="s_cas_1",
        site_id="plant-1",
        camera_id="cam-01",
        zone_id="z-1",
        track_id="t_1",
        ts_start=now_utc(),
        ts_end=now_utc(),
        person_id=pid,
        machine_status="REVIEW_CANDIDATE",
        match_score=0.41,
        model_version="buffalo_l",
        settings_version=1,
    )
    svc.store.save(s1)
    op = uuid4()
    svc.review.review(
        sighting_id="s_cas_1",
        reviewer_id=op,
        reviewer_role="OPERATOR",
        decision="CONFIRM",
        expected_state="UNVERIFIED",
    )
    with pytest.raises(ConflictError):
        svc.review.review(
            sighting_id="s_cas_1",
            reviewer_id=op,
            reviewer_role="OPERATOR",
            decision="REJECT",
            expected_state="UNVERIFIED",
        )
