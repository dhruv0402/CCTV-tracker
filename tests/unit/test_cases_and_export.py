"""Unit tests for CaseService, ReviewService, ExportService, and RetentionService."""

import hashlib
from datetime import timedelta
from uuid import uuid4

import pytest

from siona_trace.core.errors import CaseNotApprovedError, ForbiddenError, OutOfScopeError
from siona_trace.core.ids import new_id
from siona_trace.core.schemas import SightingEvent
from siona_trace.core.time import now_utc
from siona_trace.identity.gallery import InMemoryGallery
from siona_trace.perception.interfaces import LivenessChecker
from siona_trace.perception.onnx_adapters import MockFaceDetector, MockFaceEmbedder
from siona_trace.perception.quality import DefaultFaceQuality
from siona_trace.services.audit import AuditService
from siona_trace.services.cases import CaseService
from siona_trace.services.enrolment import EnrolmentService
from siona_trace.services.export import ExportService
from siona_trace.services.retention import RetentionService
from siona_trace.services.review import ReviewService
from siona_trace.store.sightings import InMemorySightingStore


class _StubLive(LivenessChecker):
    def check(self, face_crop):  # type: ignore[no-untyped-def]
        return (True, 0.99)


def test_case_lifecycle_separation_of_duties_and_scope() -> None:
    store = InMemorySightingStore()
    audit = AuditService()
    cases = CaseService(store, audit)
    now = now_utc()
    inv_id, app_id, target_pid = uuid4(), uuid4(), uuid4()

    store.save(
        SightingEvent(
            sighting_id="s_1",
            site_id="plant-1",
            camera_id="cam-01",
            zone_id="z-1",
            track_id="t_1",
            ts_start=now,
            ts_end=now,
            person_id=target_pid,
            machine_status="HIGH_CANDIDATE",
            match_score=0.85,
            model_version="face-dev-0",
            settings_version=1,
        )
    )

    c = cases.create_case(
        site_id="plant-1",
        opened_by=inv_id,
        actor_role="INVESTIGATOR",
        reason="Missing tool",
        window_start=now - timedelta(hours=1),
        window_end=now + timedelta(hours=1),
        scope_person_ids=[target_pid],
        scope_zone_ids=["z-1"],
    )
    with pytest.raises(CaseNotApprovedError):
        cases.search_movements(c.case_id, actor_id=inv_id, actor_role="INVESTIGATOR")

    cases.submit_case(c.case_id, actor_id=inv_id, actor_role="INVESTIGATOR")
    with pytest.raises(ForbiddenError):
        cases.decide_case(c.case_id, approver_id=inv_id, actor_role="APPROVER", decision="APPROVE")

    cases.decide_case(c.case_id, approver_id=app_id, actor_role="APPROVER", decision="APPROVE")
    hits = cases.search_movements(
        c.case_id, actor_id=inv_id, actor_role="INVESTIGATOR", person_id=target_pid
    )
    assert len(hits) == 1

    with pytest.raises(OutOfScopeError):
        cases.search_movements(
            c.case_id, actor_id=inv_id, actor_role="INVESTIGATOR", zone_id="z-other"
        )

    ReviewService(store, audit).review(
        sighting_id="s_1",
        reviewer_id=uuid4(),
        reviewer_role="OPERATOR",
        decision="CONFIRM",
    )
    cases.propose_verdict(
        c.case_id,
        proposer_id=inv_id,
        actor_role="INVESTIGATOR",
        reasoning="Confirmed on cam-01",
        evidence_ids=["s_1"],
    )
    with pytest.raises(ForbiddenError):
        cases.signoff_verdict(
            c.case_id, approver_id=inv_id, actor_role="APPROVER", decision="SIGNOFF"
        )

    closed = cases.signoff_verdict(
        c.case_id, approver_id=app_id, actor_role="APPROVER", decision="SIGNOFF"
    )
    assert closed.status == "CLOSED"


def test_review_export_and_retention() -> None:
    store = InMemorySightingStore()
    audit = AuditService()
    review = ReviewService(store, audit)
    export = ExportService(store, audit, "secret-key")
    enrol = EnrolmentService(
        InMemoryGallery(),
        MockFaceDetector(),
        DefaultFaceQuality(),
        MockFaceEmbedder(),
        _StubLive(),
    )
    retention = RetentionService(store, enrol, audit, sighting_retention_days=30)

    now = now_utc()
    pid = uuid4()
    store.save(
        SightingEvent(
            sighting_id="s_old",
            site_id="plant-1",
            camera_id="cam-01",
            zone_id="z-1",
            track_id=new_id("t"),
            ts_start=now - timedelta(days=40),
            ts_end=now - timedelta(days=40),
            person_id=pid,
            machine_status="REVIEW_CANDIDATE",
            model_version="face-dev-0",
            settings_version=1,
        )
    )

    pkg_unverified = export.export_case_evidence(
        case_id=uuid4(), sighting_ids=["s_old"], exported_by=uuid4(), actor_role="INVESTIGATOR"
    )
    assert pkg_unverified.includes_unverified is True
    assert (
        hashlib.sha256(pkg_unverified.manifest_json.encode()).hexdigest()
        == pkg_unverified.manifest_sha256
    )

    from siona_trace.services.export import verify_export_package

    assert verify_export_package(
        pkg_unverified.manifest_json,
        pkg_unverified.signature_hex,
        pkg_unverified.public_key_hex,
    )
    # Forged manifest signed with a different key must be rejected by trusted key
    forged_svc = ExportService(store, audit, "forger-key")
    forged_pkg = forged_svc.export_case_evidence(
        case_id=uuid4(), sighting_ids=["s_old"], exported_by=uuid4(), actor_role="INVESTIGATOR"
    )
    from cryptography.exceptions import InvalidSignature

    from siona_trace.core.config import Settings
    from siona_trace.services.export import verify_export_from_settings

    with pytest.raises(InvalidSignature):
        verify_export_package(
            forged_pkg.manifest_json,
            forged_pkg.signature_hex,
            pkg_unverified.public_key_hex,
        )
    with pytest.raises(InvalidSignature):
        verify_export_from_settings(
            forged_pkg.manifest_json,
            forged_pkg.signature_hex,
            Settings(jwt_secret="trusted-secret-key-for-test"),
        )

    # Keyring rotation: old export still verifies after a new key is added
    import json

    from siona_trace.services.export import verify_export_with_keyring

    old_key_id = json.loads(pkg_unverified.manifest_json)["key_id"]
    rotated_svc = ExportService(store, audit, "rotated-secret-v2")
    rotated_pkg = rotated_svc.export_case_evidence(
        case_id=uuid4(), sighting_ids=["s_old"], exported_by=uuid4(), actor_role="INVESTIGATOR"
    )
    new_key_id = json.loads(rotated_pkg.manifest_json)["key_id"]
    keyring = {
        old_key_id: pkg_unverified.public_key_hex,
        new_key_id: rotated_pkg.public_key_hex,
    }
    assert verify_export_with_keyring(
        pkg_unverified.manifest_json, pkg_unverified.signature_hex, keyring
    )
    assert verify_export_with_keyring(rotated_pkg.manifest_json, rotated_pkg.signature_hex, keyring)

    updated = review.review(
        sighting_id="s_old", reviewer_id=uuid4(), reviewer_role="OPERATOR", decision="CONFIRM"
    )
    assert updated.verification_state == "VERIFIED_BY_HUMAN"

    purged = retention.run_purge(as_of=now)
    assert purged["sightings_deleted"] == 1
    assert store.get("s_old") is None
