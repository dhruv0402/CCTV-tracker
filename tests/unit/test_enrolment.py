"""Unit tests for EnrolmentService (consent, quality, liveness, duplicate block, visitor expiry)."""

from datetime import timedelta
from uuid import uuid4

import numpy as np
import pytest
from numpy.typing import NDArray

from siona_trace.core.errors import ValidationError
from siona_trace.core.time import now_utc
from siona_trace.identity.gallery import InMemoryGallery
from siona_trace.perception.interfaces import LivenessChecker
from siona_trace.perception.onnx_adapters import MockFaceDetector, MockFaceEmbedder
from siona_trace.perception.quality import DefaultFaceQuality
from siona_trace.services.enrolment import EnrolmentService


class _StubLiveness(LivenessChecker):
    def __init__(self, live: bool = True) -> None:
        self._live = live

    def check(self, face_crop: NDArray[np.uint8]) -> tuple[bool, float]:
        return (self._live, 0.95 if self._live else 0.10)


def _make_sharp_image(seed: int = 1) -> NDArray[np.uint8]:
    rng = np.random.default_rng(seed)
    return rng.integers(80, 180, size=(200, 200, 3), dtype=np.uint8)


def test_enrolment_requires_consent_and_three_templates() -> None:
    gallery = InMemoryGallery()
    svc = EnrolmentService(
        gallery,
        MockFaceDetector(),
        DefaultFaceQuality(min_face_px=20, blur_threshold=10.0),
        MockFaceEmbedder(),
        _StubLiveness(True),
    )
    person = svc.create_enrolment(
        full_name="Test Worker", person_type="EMPLOYEE", employee_code="E-1"
    )
    with pytest.raises(ValidationError):
        svc.upload_images(person.person_id, [_make_sharp_image(1)])

    svc.record_consent(person.person_id, notice_version="v1", language="en", recorded_by=uuid4())
    res = svc.upload_images(
        person.person_id,
        [_make_sharp_image(1), _make_sharp_image(2), _make_sharp_image(3)],
    )
    assert all(r.accepted for r in res)
    active = svc.activate(person.person_id)
    assert active.status == "ACTIVE"
    assert len(gallery.all_templates()) == 3


def test_liveness_failure_rejects_image() -> None:
    gallery = InMemoryGallery()
    svc = EnrolmentService(
        gallery,
        MockFaceDetector(),
        DefaultFaceQuality(min_face_px=20, blur_threshold=10.0),
        MockFaceEmbedder(),
        _StubLiveness(False),
    )
    person = svc.create_enrolment(full_name="Spoof Test", person_type="EMPLOYEE")
    svc.record_consent(person.person_id, notice_version="v1", language="en", recorded_by=uuid4())
    res = svc.upload_images(person.person_id, [_make_sharp_image(1)])
    assert not res[0].accepted
    assert "liveness_failed" in res[0].reasons


def test_duplicate_face_blocked() -> None:
    gallery = InMemoryGallery()
    svc = EnrolmentService(
        gallery,
        MockFaceDetector(),
        DefaultFaceQuality(min_face_px=20, blur_threshold=10.0),
        MockFaceEmbedder(),
        _StubLiveness(True),
        duplicate_threshold=0.99,
    )
    p1 = svc.create_enrolment(full_name="Person One", person_type="EMPLOYEE")
    svc.record_consent(p1.person_id, notice_version="v1", language="en", recorded_by=uuid4())
    svc.upload_images(p1.person_id, [_make_sharp_image(10)] * 3)

    p2 = svc.create_enrolment(full_name="Person Two", person_type="EMPLOYEE")
    svc.record_consent(p2.person_id, notice_version="v1", language="en", recorded_by=uuid4())
    res2 = svc.upload_images(p2.person_id, [_make_sharp_image(10)])
    assert not res2[0].accepted
    assert "duplicate_face_detected" in res2[0].reasons


def test_visitor_requires_expiry_and_expires() -> None:
    gallery = InMemoryGallery()
    svc = EnrolmentService(
        gallery,
        MockFaceDetector(),
        DefaultFaceQuality(min_face_px=20, blur_threshold=10.0),
        MockFaceEmbedder(),
        _StubLiveness(True),
    )
    with pytest.raises(ValidationError):
        svc.create_enrolment(full_name="Visitor No Exp", person_type="VISITOR")

    past = now_utc() - timedelta(hours=1)
    v = svc.create_enrolment(full_name="Visitor One", person_type="VISITOR", expires_at=past)
    svc.record_consent(v.person_id, notice_version="v1", language="en", recorded_by=uuid4())
    svc.upload_images(
        v.person_id, [_make_sharp_image(5), _make_sharp_image(6), _make_sharp_image(7)]
    )
    svc.activate(v.person_id)
    assert len(gallery.all_templates()) == 3

    expired = svc.expire_visitors()
    assert expired == 1
    assert len(gallery.all_templates()) == 0
