"""FastAPI /v1 application with server-side RBAC and audit logging."""

import os
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Literal
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from siona_trace.api.auth import AuthenticatedUser, LocalAuthProvider, Role
from siona_trace.api.rbac import require_roles, require_site_access, set_auth_provider
from siona_trace.core.config import get_settings
from siona_trace.core.errors import SionaError
from siona_trace.core.logging import configure_logging
from siona_trace.core.schemas import IngestSighting, SightingEvent
from siona_trace.identity.gallery import Gallery, InMemoryGallery
from siona_trace.perception.interfaces import LivenessChecker
from siona_trace.perception.onnx_adapters import MockFaceDetector, MockFaceEmbedder
from siona_trace.perception.quality import DefaultFaceQuality
from siona_trace.services.alerts import AlertService
from siona_trace.services.audit import AuditLog, AuditService
from siona_trace.services.cases import CaseRecord, CaseService
from siona_trace.services.enrolment import EnrolmentService
from siona_trace.services.export import ExportService
from siona_trace.services.review import ReviewDecision, ReviewService
from siona_trace.store.sightings import InMemorySightingStore, SightingStore


class _DefaultLiveness(LivenessChecker):
    def check(self, face_crop):  # type: ignore[no-untyped-def]
        return (True, 0.95)


@dataclass
class AppServices:
    auth: LocalAuthProvider
    audit: AuditLog
    store: SightingStore
    gallery: Gallery
    enrolment: EnrolmentService
    review: ReviewService
    cases: CaseService
    export: ExportService
    alerts: AlertService


class LoginRequest(BaseModel):
    username: str
    password: str
    totp: str = ""


class CreateEnrolmentRequest(BaseModel):
    full_name: str
    person_type: Literal["EMPLOYEE", "VISITOR", "CONTRACTOR"]
    employee_code: str | None = None
    expires_at: datetime | None = None


class ReviewRequest(BaseModel):
    decision: ReviewDecision
    note: str | None = None
    new_person_id: UUID | None = None


class CreateCaseRequest(BaseModel):
    site_id: str
    reason: str
    window_start: datetime
    window_end: datetime
    scope_person_ids: list[UUID] = []
    scope_zone_ids: list[str] = []


class CaseDecisionRequest(BaseModel):
    decision: Literal["APPROVE", "REJECT"]


class VerdictRequest(BaseModel):
    reasoning: str
    evidence_ids: list[str] = []


class SignoffRequest(BaseModel):
    decision: Literal["SIGNOFF", "RETURN"]


def create_app(services: AppServices | None = None) -> FastAPI:
    settings = get_settings()
    settings.validate_production()
    configure_logging(settings.log_level)
    if services is None:
        use_pg = os.environ.get("USE_POSTGRES") == "1" or settings.env == "production"
        audit: AuditLog
        store: SightingStore
        gallery: Gallery
        user_repo = None
        person_repo = None
        review_repo = None
        case_repo = None
        if use_pg:
            import base64

            from siona_trace.identity.pg_gallery import PgVectorGallery
            from siona_trace.services.audit import PostgresAuditService
            from siona_trace.store.pg_repos import (
                PostgresCaseRepo,
                PostgresPersonRepo,
                PostgresReviewRepo,
                PostgresUserRepo,
            )
            from siona_trace.store.pg_sightings import PostgresSightingStore

            audit = PostgresAuditService(settings.database_sync_url)
            store = PostgresSightingStore(settings.database_sync_url)
            gallery = PgVectorGallery(settings.database_sync_url)
            key_bytes = base64.b64decode(settings.envelope_key_b64)
            user_repo = PostgresUserRepo(settings.database_sync_url, key_bytes=key_bytes)
            person_repo = PostgresPersonRepo(settings.database_sync_url)
            review_repo = PostgresReviewRepo(settings.database_sync_url)
            case_repo = PostgresCaseRepo(settings.database_sync_url)
        else:
            audit = AuditService()
            store = InMemorySightingStore()
            gallery = InMemoryGallery()
        auth = LocalAuthProvider(settings.jwt_secret, env=settings.env, user_repo=user_repo)
        enrolment = EnrolmentService(
            gallery,
            MockFaceDetector(),
            DefaultFaceQuality(),
            MockFaceEmbedder(),
            _DefaultLiveness(),
            person_repo=person_repo,
        )
        review = ReviewService(store, audit, review_repo=review_repo)
        cases = CaseService(store, audit, case_repo=case_repo)
        export = ExportService(store, audit, settings.export_signing_seed_b64)
        alerts = AlertService(
            restricted_zones={"z-stores", "z-server-room", "z-qc-lab", "z-vault"},
            zone_permissions={},
            unknown_cooldown_s=settings.unknown_alert_cooldown_s,
        )
        services = AppServices(
            auth, audit, store, gallery, enrolment, review, cases, export, alerts
        )
        if (
            os.environ.get("SIONA_DEMO_SEED") == "1"
            and os.environ.get("ENV", settings.env) == "development"
            and Path("sim/output").exists()
        ):
            from scripts.replay_mock import replay_to_store
            from scripts.seed_from_sim import load_sim_world

            world = load_sim_world(Path("sim/output"))
            replay_to_store(Path("sim/output"), store, world, instant=True)
            auth.register_user(
                username="operator",
                password="demo-password-123",
                role="OPERATOR",
                totp_secret="JBSWY3DPEHPK3PXP",
            )
            auth.register_user(
                username="investigator",
                password="demo-password-123",
                role="INVESTIGATOR",
                totp_secret="JBSWY3DPEHPK3PXP",
            )

    set_auth_provider(services.auth)
    app = FastAPI(title="Siona Trace API", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def security_headers(request, call_next):  # type: ignore[no-untyped-def]
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data: blob:; "
            "style-src 'self' 'unsafe-inline'; frame-ancestors 'none'"
        )
        if settings.env == "production":
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response

    login_attempts: dict[str, list[float]] = {}
    login_window_s = 60.0
    login_max_requests = 10

    app.state.services = services

    @app.get("/v1/health")
    def health() -> dict[str, object]:
        has_mock = any(s.model_version == "mock-0" for s in services.store.list_all(limit=100))
        return {"status": "ok", "simulated_data": has_mock}

    @app.post("/v1/internal/sightings")
    def ingest_sighting(payload: IngestSighting) -> dict[str, str]:
        if os.environ.get("ENV", settings.env) in ("production", "staging"):
            raise HTTPException(
                status_code=403,
                detail="Internal ingest endpoint is disabled in production/staging",
            )
        sighting = SightingEvent(**payload.model_dump(), verification_state="UNVERIFIED")
        services.store.save(sighting)
        return {"sighting_id": sighting.sighting_id, "status": "stored"}

    @app.get("/v1/layout")
    def get_layout(
        _user: AuthenticatedUser = Depends(
            require_roles("ADMIN", "OPERATOR", "INVESTIGATOR", "APPROVER")
        ),
    ) -> dict[str, object]:
        import json

        layout_path = Path("sim/output/factory_layout.json")
        if layout_path.exists():
            return json.loads(layout_path.read_text(encoding="utf-8"))  # type: ignore[no-any-return]
        return {"site_id": "plant-1", "zones": [], "cameras": [], "camera_edges": []}

    @app.post("/v1/auth/login")
    def login(body: LoginRequest, request: Request) -> dict[str, str]:
        import time

        client_ip = request.client.host if request.client else "unknown"
        now_m = time.monotonic()
        recent = [t for t in login_attempts.get(client_ip, []) if (now_m - t) < login_window_s]
        if len(recent) >= login_max_requests:
            raise HTTPException(
                status_code=429,
                detail="Too many login attempts. Please wait and retry.",
            )
        recent.append(now_m)
        login_attempts[client_ip] = recent
        try:
            token = services.auth.authenticate(body.username, body.password, body.totp)
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        return {"access_token": token, "token_type": "bearer"}

    @app.post("/v1/enrolments")
    def create_enrolment(
        body: CreateEnrolmentRequest,
        user: AuthenticatedUser = Depends(require_roles("ENROLMENT_OFFICER")),
    ) -> dict[str, str]:
        try:
            rec = services.enrolment.create_enrolment(
                full_name=body.full_name,
                person_type=body.person_type,
                employee_code=body.employee_code,
                expires_at=body.expires_at,
            )
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        services.audit.record(
            actor_id=user.user_id,
            actor_role=user.role,
            action="enrolment.created",
            target_type="person",
            target_id=str(rec.person_id),
        )
        return {"person_id": str(rec.person_id), "status": rec.status}

    @app.delete("/v1/enrolments/{person_id}")
    def delete_enrolment(
        person_id: UUID,
        user: AuthenticatedUser = Depends(require_roles("ENROLMENT_OFFICER")),
    ) -> dict[str, str]:
        try:
            rec = services.enrolment.withdraw_or_exit(person_id, reason="WITHDRAWN")
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        services.audit.record(
            actor_id=user.user_id,
            actor_role=user.role,
            action="enrolment.deleted",
            target_type="person",
            target_id=str(person_id),
        )
        return {"person_id": str(rec.person_id), "status": rec.status}

    @app.get("/v1/alerts")
    def list_alerts(
        _user: AuthenticatedUser = Depends(require_roles("OPERATOR", "INVESTIGATOR")),
    ) -> dict[str, object]:
        alerts = []
        for s in services.store.list_all(limit=200):
            al = services.alerts.evaluate(s)
            if al is not None:
                alerts.append(al.model_dump(mode="json"))
            if len(alerts) >= 50:
                break
        return {"items": alerts}

    @app.get("/v1/review/queue")
    def review_queue(
        reveal: bool = False,
        status: str = "UNVERIFIED",
        limit: int = 50,
        offset: int = 0,
        user: AuthenticatedUser = Depends(require_roles("OPERATOR")),
    ) -> dict[str, object]:
        if reveal:
            services.audit.record(
                actor_id=user.user_id,
                actor_role=user.role,
                action="review.thumbnail_revealed",
            )
        all_sightings = services.store.list_all(limit=1000)
        filtered = (
            all_sightings
            if status == "ALL"
            else [s for s in all_sightings if s.verification_state == status]
        )
        page = filtered[offset : offset + limit]
        blurred = not reveal
        items = [
            {
                "sighting_id": s.sighting_id,
                "camera_id": s.camera_id,
                "zone_id": s.zone_id,
                "ts_start": s.ts_start.isoformat(),
                "person_id": str(s.person_id) if s.person_id else None,
                "machine_status": s.machine_status,
                "verification_state": s.verification_state,
                "display_label": "candidate"
                if s.verification_state != "VERIFIED_BY_HUMAN"
                else "verified",
                "blurred": blurred,
                "match_score": s.match_score,
                "crop_url": (
                    f"/v1/sightings/{s.sighting_id}/crop?blurred={str(blurred).lower()}"
                    if s.thumbnail_ref
                    else None
                ),
                "reference_url": (f"/v1/persons/{s.person_id}/reference" if s.person_id else None),
            }
            for s in page
        ]
        return {"items": items, "total": len(filtered), "limit": limit, "offset": offset}

    @app.post("/v1/sightings/{sighting_id}/review")
    def review_sighting(
        sighting_id: str,
        body: ReviewRequest,
        user: AuthenticatedUser = Depends(require_roles("OPERATOR", "INVESTIGATOR")),
    ) -> dict[str, str]:
        try:
            updated = services.review.review(
                sighting_id=sighting_id,
                reviewer_id=user.user_id,
                reviewer_role=user.role,
                decision=body.decision,
                note=body.note,
                new_person_id=body.new_person_id,
            )
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        return {
            "sighting_id": updated.sighting_id,
            "verification_state": updated.verification_state,
        }

    @app.get("/v1/sightings/{sighting_id}/crop")
    def get_sighting_crop(
        sighting_id: str,
        blurred: bool = True,
        user: AuthenticatedUser = Depends(require_roles("OPERATOR", "INVESTIGATOR")),
    ) -> Response:
        import cv2
        import numpy as np

        s = services.store.get(sighting_id)
        if s is None or not s.thumbnail_ref:
            raise HTTPException(status_code=404, detail="Crop not found")
        if not blurred:
            services.audit.record(
                actor_id=user.user_id,
                actor_role=user.role,
                action="review.crop_revealed",
                target_id=sighting_id,
            )
        img = np.full((112, 112, 3), 128, dtype=np.uint8)
        obj_store = getattr(services, "object_store", None)
        if obj_store is not None:
            try:
                raw = obj_store.get_bytes(s.thumbnail_ref)
                decoded = cv2.imdecode(np.frombuffer(raw, dtype=np.uint8), cv2.IMREAD_COLOR)
                if decoded is not None:
                    img = decoded
            except Exception:
                pass
        if blurred:
            img = cv2.GaussianBlur(img, (31, 31), 15)
        ok, buf = cv2.imencode(".jpg", img)
        if not ok:
            raise HTTPException(status_code=500, detail="Failed to encode crop")
        return Response(content=buf.tobytes(), media_type="image/jpeg")

    @app.get("/v1/persons/{person_id}/reference")
    def get_person_reference(
        person_id: UUID,
        user: AuthenticatedUser = Depends(require_roles("OPERATOR", "INVESTIGATOR")),
    ) -> Response:
        import cv2
        import numpy as np

        if not any(t.person_id == person_id for t in services.gallery.all_templates()):
            raise HTTPException(status_code=404, detail="Reference not found")
        img = np.full((112, 112, 3), 160, dtype=np.uint8)
        ok, buf = cv2.imencode(".jpg", img)
        if not ok:
            raise HTTPException(status_code=500, detail="Failed to encode reference")
        return Response(content=buf.tobytes(), media_type="image/jpeg")

    @app.get("/v1/cases")
    def list_cases(
        user: AuthenticatedUser = Depends(require_roles("INVESTIGATOR", "APPROVER")),
    ) -> dict[str, object]:
        items = [
            {
                "case_id": str(c.case_id),
                "site_id": c.site_id,
                "reason": c.reason,
                "status": c.status,
                "window_start": c.window_start.isoformat(),
                "window_end": c.window_end.isoformat(),
            }
            for c in services.cases._cases.values()
            if c.site_id in user.site_scope
        ]
        return {"items": items}

    @app.post("/v1/cases")
    def create_case(
        body: CreateCaseRequest,
        user: AuthenticatedUser = Depends(require_roles("INVESTIGATOR")),
    ) -> dict[str, str]:
        require_site_access(user, body.site_id)
        try:
            rec = services.cases.create_case(
                site_id=body.site_id,
                opened_by=user.user_id,
                actor_role=user.role,
                reason=body.reason,
                window_start=body.window_start,
                window_end=body.window_end,
                scope_person_ids=body.scope_person_ids,
                scope_zone_ids=body.scope_zone_ids,
            )
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        return {"case_id": str(rec.case_id), "status": rec.status}

    @app.post("/v1/enrolments/{person_id}/consent")
    def record_enrolment_consent(
        person_id: UUID,
        notice_version: str = "v1",
        language: str = "en",
        user: AuthenticatedUser = Depends(require_roles("ENROLMENT_OFFICER")),
    ) -> dict[str, str]:
        try:
            cid = services.enrolment.record_consent(
                person_id,
                notice_version=notice_version,
                language=language,
                recorded_by=user.user_id,
            )
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        return {"consent_id": str(cid), "person_id": str(person_id)}

    @app.post("/v1/enrolments/{person_id}/activate")
    def activate_enrolment(
        person_id: UUID,
        user: AuthenticatedUser = Depends(require_roles("ENROLMENT_OFFICER")),
    ) -> dict[str, str]:
        try:
            rec = services.enrolment.activate(person_id)
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        return {"person_id": str(rec.person_id), "status": rec.status}

    case_access_responses = {403: {"description": "Case access denied"}}

    def require_case_access(*roles: Role) -> Callable[..., tuple[AuthenticatedUser, CaseRecord]]:
        def authorize_case(
            case_id: UUID, user: AuthenticatedUser = Depends(require_roles(*roles))
        ) -> tuple[AuthenticatedUser, CaseRecord]:
            try:
                case = services.cases._get(case_id)
            except SionaError as exc:
                raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
            require_site_access(user, case.site_id)
            return user, case

        return authorize_case

    @app.post("/v1/cases/{case_id}/evidence", responses=case_access_responses)
    def pin_case_evidence(
        case_id: UUID,
        sighting_id: str,
        access: tuple[AuthenticatedUser, CaseRecord] = Depends(require_case_access("INVESTIGATOR")),
    ) -> dict[str, object]:
        user, rec = access
        try:
            sighting = services.store.get(sighting_id)
            if sighting is None:
                raise HTTPException(status_code=404, detail=f"Sighting not found: {sighting_id}")
            if sighting.site_id != rec.site_id:
                raise HTTPException(
                    status_code=403,
                    detail="Sighting does not belong to the case site",
                )
            rec = services.cases.pin_evidence(
                case_id, sighting_id=sighting_id, actor_id=user.user_id, actor_role=user.role
            )
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        return {"case_id": str(rec.case_id), "pinned_sighting_ids": list(rec.pinned_sighting_ids)}

    @app.post("/v1/cases/{case_id}/export", responses=case_access_responses)
    def export_case_bundle(
        case_id: UUID,
        access: tuple[AuthenticatedUser, CaseRecord] = Depends(
            require_case_access("INVESTIGATOR", "APPROVER")
        ),
    ) -> dict[str, object]:
        user, rec = access
        try:
            pkg = services.export.export_case_evidence(
                case_id=case_id,
                sighting_ids=list(rec.pinned_sighting_ids),
                exported_by=user.user_id,
                actor_role=user.role,
            )
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        return {
            "export_id": str(pkg.export_id),
            "manifest_sha256": pkg.manifest_sha256,
            "includes_unverified": pkg.includes_unverified,
        }

    @app.post("/v1/cases/{case_id}/submit", responses=case_access_responses)
    def submit_case(
        case_id: UUID,
        access: tuple[AuthenticatedUser, CaseRecord] = Depends(require_case_access("INVESTIGATOR")),
    ) -> dict[str, str]:
        user, _case = access
        try:
            rec = services.cases.submit_case(case_id, actor_id=user.user_id, actor_role=user.role)
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        return {"case_id": str(rec.case_id), "status": rec.status}

    @app.post("/v1/cases/{case_id}/decision", responses=case_access_responses)
    def decide_case(
        case_id: UUID,
        body: CaseDecisionRequest,
        access: tuple[AuthenticatedUser, CaseRecord] = Depends(require_case_access("APPROVER")),
    ) -> dict[str, str]:
        user, _case = access
        try:
            rec = services.cases.decide_case(
                case_id, approver_id=user.user_id, actor_role=user.role, decision=body.decision
            )
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        return {"case_id": str(rec.case_id), "status": rec.status}

    @app.get("/v1/cases/{case_id}/movements", responses=case_access_responses)
    def search_movements(
        case_id: UUID,
        person_id: UUID | None = None,
        zone_id: str | None = None,
        access: tuple[AuthenticatedUser, CaseRecord] = Depends(
            require_case_access("INVESTIGATOR", "APPROVER")
        ),
    ) -> dict[str, object]:
        user, _case = access
        try:
            items = services.cases.search_movements(
                case_id,
                actor_id=user.user_id,
                actor_role=user.role,
                person_id=person_id,
                zone_id=zone_id,
            )
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        return {"items": [s.model_dump(mode="json") for s in items]}

    @app.post("/v1/cases/{case_id}/verdict", responses=case_access_responses)
    def propose_verdict(
        case_id: UUID,
        body: VerdictRequest,
        access: tuple[AuthenticatedUser, CaseRecord] = Depends(require_case_access("INVESTIGATOR")),
    ) -> dict[str, str]:
        user, _case = access
        try:
            rec = services.cases.propose_verdict(
                case_id,
                proposer_id=user.user_id,
                actor_role=user.role,
                reasoning=body.reasoning,
                evidence_ids=body.evidence_ids,
            )
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        return {"case_id": str(rec.case_id), "status": rec.status}

    @app.post("/v1/cases/{case_id}/verdict/signoff", responses=case_access_responses)
    def signoff_verdict(
        case_id: UUID,
        body: SignoffRequest,
        access: tuple[AuthenticatedUser, CaseRecord] = Depends(require_case_access("APPROVER")),
    ) -> dict[str, str]:
        user, _case = access
        try:
            rec = services.cases.signoff_verdict(
                case_id, approver_id=user.user_id, actor_role=user.role, decision=body.decision
            )
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        return {"case_id": str(rec.case_id), "status": rec.status}

    @app.get("/v1/audit")
    def get_audit(
        user: AuthenticatedUser = Depends(require_roles("AUDITOR")),
    ) -> dict[str, object]:
        services.audit.record(actor_id=user.user_id, actor_role=user.role, action="audit.queried")
        return {
            "rows": [
                {"id": r.id, "action": r.action, "actor_role": r.actor_role}
                for r in services.audit.query()
            ]
        }

    @app.get("/v1/audit/verify")
    def verify_audit(
        _user: AuthenticatedUser = Depends(require_roles("AUDITOR")),
    ) -> dict[str, object]:
        ok, checked, broken_id = services.audit.verify_chain()
        return {"ok": ok, "checked": checked, "first_broken_id": broken_id}

    @app.put("/v1/admin/thresholds")
    def update_thresholds(
        user: AuthenticatedUser = Depends(require_roles("ADMIN")),
    ) -> dict[str, str]:
        services.audit.record(
            actor_id=user.user_id, actor_role=user.role, action="admin.thresholds_updated"
        )
        return {"status": "updated"}

    return app
