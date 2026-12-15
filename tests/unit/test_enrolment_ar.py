from __future__ import annotations

from types import SimpleNamespace
from typing import Any
from unittest.mock import patch
from uuid import uuid4

import numpy as np
from numpy.typing import NDArray

from siona_trace.identity.gallery import InMemoryGallery
from siona_trace.perception.interfaces import DetectedFace
from siona_trace.services.enrolment import EnrolmentService


class _DummyDetector:
    model_id = "det-test"

    def detect(self, image: NDArray[np.uint8]) -> list[DetectedFace]:
        lm = np.array(
            [[30.0, 40.0], [70.0, 40.0], [50.0, 60.0], [35.0, 80.0], [65.0, 80.0]],
            dtype=np.float32,
        )
        return [DetectedFace(bbox=(10.0, 10.0, 90.0, 90.0), confidence=0.99, landmarks=lm)]


class _DummyQuality:
    def assess(self, image: NDArray[np.uint8], face: DetectedFace) -> Any:
        return SimpleNamespace(is_usable=True, score=0.9, blur_score=0.9, pose_ok=True, reasons=[])


class _DummyLiveness:
    def check(self, face_crop: NDArray[np.uint8]) -> tuple[bool, float]:
        return True, 0.99


class _DummyEmbedder:
    model_id = "buffalo_l"
    embedding_dim = 512

    def embed(self, face_crop: NDArray[np.uint8]) -> NDArray[np.float32]:
        v = np.zeros(512, dtype=np.float32)
        v[0] = 1.0
        return v


def test_enrolment_uses_align_face_and_embedder_model_id() -> None:
    gallery = InMemoryGallery()
    svc = EnrolmentService(
        gallery=gallery,
        detector=_DummyDetector(),
        quality_gate=_DummyQuality(),
        embedder=_DummyEmbedder(),
        liveness=_DummyLiveness(),
    )
    person = svc.create_enrolment(full_name="Test Person", person_type="EMPLOYEE")
    svc.record_consent(person.person_id, notice_version="v1", language="en", recorded_by=uuid4())

    img = np.zeros((120, 120, 3), dtype=np.uint8)
    with patch("siona_trace.services.enrolment.align_face") as mock_align:
        mock_align.return_value = np.zeros((112, 112, 3), dtype=np.uint8)
        res = svc.upload_images(person.person_id, [img])

    assert len(res) == 1
    assert res[0].accepted is True
    mock_align.assert_called_once()
    tmpls = gallery.all_templates()
    assert len(tmpls) == 1
    assert tmpls[0].model_version == "buffalo_l"
