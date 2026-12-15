"""Enrolment service: consent, quality+liveness gate, duplicate check, visitor expiry."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal
from uuid import UUID, uuid4

import numpy as np
from numpy.typing import NDArray

from siona_trace.core.errors import ValidationError
from siona_trace.core.logging import get_logger
from siona_trace.core.time import now_utc
from siona_trace.identity.gallery import Gallery, GalleryTemplate
from siona_trace.identity.matcher import cosine_similarity
from siona_trace.perception.interfaces import (
    FaceDetector,
    FaceEmbedder,
    FaceQuality,
    LivenessChecker,
)
from siona_trace.perception.onnx_adapters import align_face

logger = get_logger(__name__)

PersonType = Literal["EMPLOYEE", "VISITOR", "CONTRACTOR"]
EnrolmentStatus = Literal[
    "DRAFT",
    "CONSENT_RECORDED",
    "TEMPLATES_ACCEPTED",
    "ACTIVE",
    "EXPIRED",
    "WITHDRAWN",
    "EXITED",
    "DELETED",
]


@dataclass
class PersonRecord:
    person_id: UUID
    employee_code: str | None
    full_name: str
    person_type: PersonType
    status: EnrolmentStatus = "DRAFT"
    expires_at: datetime | None = None
    consent_recorded: bool = False
    template_count: int = 0


@dataclass
class ImageUploadResult:
    accepted: bool
    quality: float
    liveness_score: float
    reasons: list[str] = field(default_factory=list)


class EnrolmentService:
    """Manage person enrolment, consent, biometric templates, and visitor expiry."""

    def __init__(
        self,
        gallery: Gallery,
        detector: FaceDetector,
        quality_gate: FaceQuality,
        embedder: FaceEmbedder,
        liveness: LivenessChecker,
        *,
        min_templates: int = 3,
        duplicate_threshold: float = 0.85,
        model_version: str | None = None,
        person_repo: object | None = None,
    ) -> None:
        self._gallery = gallery
        self._detector = detector
        self._quality_gate = quality_gate
        self._embedder = embedder
        self._liveness = liveness
        self._min_templates = min_templates
        self._duplicate_threshold = duplicate_threshold
        self._model_version: str = (
            model_version
            if model_version is not None
            else str(getattr(embedder, "model_id", "face-dev-0"))
        )
        self._persons: dict[UUID, PersonRecord] = {}
        self._person_repo = person_repo

    def create_enrolment(
        self,
        *,
        full_name: str,
        person_type: PersonType,
        employee_code: str | None = None,
        expires_at: datetime | None = None,
    ) -> PersonRecord:
        if person_type == "VISITOR" and expires_at is None:
            raise ValidationError("VISITOR enrolment requires expires_at.")
        pid = uuid4()
        rec = PersonRecord(
            person_id=pid,
            employee_code=employee_code,
            full_name=full_name,
            person_type=person_type,
            expires_at=expires_at,
        )
        self._persons[pid] = rec
        if self._person_repo is not None:
            self._person_repo.upsert_person(  # type: ignore[attr-defined]
                person_id=rec.person_id,
                employee_code=rec.employee_code,
                full_name=rec.full_name,
                person_type=rec.person_type,
                status=rec.status,
                expires_at=rec.expires_at,
            )
        logger.info("enrolment_created", person_id=str(pid), person_type=person_type)
        return rec

    def record_consent(
        self, person_id: UUID, *, notice_version: str, language: str, recorded_by: UUID
    ) -> UUID:
        rec = self._get_person(person_id)
        rec.consent_recorded = True
        if rec.status == "DRAFT":
            rec.status = "CONSENT_RECORDED"
        cid = uuid4()
        if self._person_repo is not None:
            self._person_repo.insert_consent(  # type: ignore[attr-defined]
                consent_id=cid,
                person_id=person_id,
                notice_version=notice_version,
                language=language,
                given_at=now_utc(),
                recorded_by=recorded_by,
            )
            self._person_repo.upsert_person(  # type: ignore[attr-defined]
                person_id=rec.person_id,
                employee_code=rec.employee_code,
                full_name=rec.full_name,
                person_type=rec.person_type,
                status=rec.status,
                expires_at=rec.expires_at,
            )
        logger.info(
            "consent_recorded",
            person_id=str(person_id),
            consent_id=str(cid),
            notice_version=notice_version,
            language=language,
            recorded_by=str(recorded_by),
        )
        return cid

    def upload_images(
        self, person_id: UUID, images: list[NDArray[np.uint8]]
    ) -> list[ImageUploadResult]:
        rec = self._get_person(person_id)
        if not rec.consent_recorded:
            raise ValidationError("Consent must be recorded before uploading enrolment images.")

        results: list[ImageUploadResult] = []
        existing_templates = self._gallery.all_templates()

        for img in images:
            dets = self._detector.detect(img)
            if not dets:
                results.append(ImageUploadResult(False, 0.0, 0.0, ["no_face_detected"]))
                continue

            face = max(dets, key=lambda d: d.confidence)
            q = self._quality_gate.assess(img, face)
            if not q.is_usable:
                results.append(ImageUploadResult(False, q.score, 0.0, q.reasons))
                continue

            x1, y1, x2, y2 = (int(v) for v in face.bbox)
            crop = img[max(0, y1) : max(1, y2), max(0, x1) : max(1, x2)]
            is_live, live_score = self._liveness.check(crop)
            if not is_live:
                results.append(ImageUploadResult(False, q.score, live_score, ["liveness_failed"]))
                continue

            aligned = align_face(img, face.landmarks) if face.landmarks is not None else crop
            emb = self._embedder.embed(aligned)
            # Duplicate-face check against other enrolled persons
            is_dup = any(
                t.person_id != person_id
                and cosine_similarity(emb, t.embedding) >= self._duplicate_threshold
                for t in existing_templates
            )
            if is_dup:
                results.append(
                    ImageUploadResult(False, q.score, live_score, ["duplicate_face_detected"])
                )
                continue

            tmpl = GalleryTemplate(
                template_id=uuid4(),
                person_id=person_id,
                embedding=emb,
                model_version=self._model_version,
                quality=q.score,
            )
            self._gallery.add_template(tmpl)
            existing_templates.append(tmpl)
            rec.template_count += 1
            results.append(ImageUploadResult(True, q.score, live_score, []))

        if rec.template_count >= self._min_templates and rec.status == "CONSENT_RECORDED":
            rec.status = "TEMPLATES_ACCEPTED"

        return results

    def activate(self, person_id: UUID) -> PersonRecord:
        rec = self._get_person(person_id)
        if rec.status in ("WITHDRAWN", "EXITED", "DELETED"):
            raise ValidationError(f"Cannot activate person in status {rec.status}.")
        if not rec.consent_recorded:
            raise ValidationError("Cannot activate without consent.")
        if rec.template_count < self._min_templates:
            raise ValidationError(
                f"Cannot activate: {rec.template_count}/{self._min_templates} templates accepted."
            )
        rec.status = "ACTIVE"
        logger.info("enrolment_activated", person_id=str(person_id))
        return rec

    def withdraw_or_exit(
        self, person_id: UUID, *, reason: Literal["WITHDRAWN", "EXITED"] = "WITHDRAWN"
    ) -> PersonRecord:
        rec = self._get_person(person_id)
        rec.status = reason
        self._gallery.remove_person(person_id)
        rec.template_count = 0
        logger.info("enrolment_erased", person_id=str(person_id), reason=reason)
        return rec

    def expire_visitors(self, as_of: datetime | None = None) -> int:
        now = as_of or now_utc()
        expired_count = 0
        for rec in self._persons.values():
            if (
                rec.person_type == "VISITOR"
                and rec.status == "ACTIVE"
                and rec.expires_at is not None
                and rec.expires_at <= now
            ):
                rec.status = "EXPIRED"
                self._gallery.remove_person(rec.person_id)
                rec.template_count = 0
                expired_count += 1
                logger.info("visitor_expired", person_id=str(rec.person_id))
        return expired_count

    def _get_person(self, person_id: UUID) -> PersonRecord:
        rec = self._persons.get(person_id)
        if rec is None:
            raise ValidationError(f"Unknown person_id: {person_id}")
        return rec
