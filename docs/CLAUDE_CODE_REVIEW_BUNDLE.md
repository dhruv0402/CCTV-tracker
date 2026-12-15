# Siona Trace — Full Source Code Review Bundle

## 
```python
"""Server-side RBAC FastAPI dependencies."""

from collections.abc import Callable

from fastapi import Depends, Header, HTTPException, status

from siona_trace.api.auth import AuthenticatedUser, AuthProvider, Role
from siona_trace.core.errors import ForbiddenError

_auth_provider: AuthProvider | None = None


def set_auth_provider(provider: AuthProvider) -> None:
    global _auth_provider
    _auth_provider = provider


def get_current_user(authorization: str | None = Header(default=None)) -> AuthenticatedUser:
    if _auth_provider is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="AuthProvider not configured",
        )
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Bearer token",
        )
    token = authorization.removeprefix("Bearer ").strip()
    try:
        return _auth_provider.verify_token(token)
    except ForbiddenError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=exc.message) from exc


def require_roles(*allowed_roles: Role) -> Callable[..., AuthenticatedUser]:
    """Enforce role membership server-side."""

    def _checker(user: AuthenticatedUser = Depends(get_current_user)) -> AuthenticatedUser:
        if user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role {user.role} is not permitted for this endpoint",
            )
        return user

    return _checker

```

## 
```python
"""FastAPI /v1 application with server-side RBAC and audit logging."""

import os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Literal
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from siona_trace.api.auth import AuthenticatedUser, LocalAuthProvider
from siona_trace.api.rbac import require_roles, set_auth_provider
from siona_trace.core.config import get_settings
from siona_trace.core.errors import SionaError
from siona_trace.core.schemas import SightingEvent
from siona_trace.identity.gallery import InMemoryGallery
from siona_trace.perception.interfaces import LivenessChecker
from siona_trace.perception.onnx_adapters import MockFaceDetector, MockFaceEmbedder
from siona_trace.perception.quality import DefaultFaceQuality
from siona_trace.services.audit import AuditService
from siona_trace.services.cases import CaseService
from siona_trace.services.enrolment import EnrolmentService
from siona_trace.services.export import ExportService
from siona_trace.services.review import ReviewDecision, ReviewService
from siona_trace.store.sightings import InMemorySightingStore


class _DefaultLiveness(LivenessChecker):
    def check(self, face_crop):  # type: ignore[no-untyped-def]
        return (True, 0.95)


@dataclass
class AppServices:
    auth: LocalAuthProvider
    audit: AuditService
    store: InMemorySightingStore
    gallery: InMemoryGallery
    enrolment: EnrolmentService
    review: ReviewService
    cases: CaseService
    export: ExportService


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
    if services is None:
        auth = LocalAuthProvider(settings.jwt_secret)
        use_pg = os.environ.get("USE_POSTGRES") == "1" or settings.env == "production"
        if use_pg:
            from siona_trace.identity.pg_gallery import PgVectorGallery
            from siona_trace.services.audit import PostgresAuditService
            from siona_trace.store.pg_sightings import PostgresSightingStore

            audit = PostgresAuditService(settings.database_sync_url)  # type: ignore[assignment]
            store = PostgresSightingStore(settings.database_sync_url)  # type: ignore[assignment]
            gallery = PgVectorGallery(settings.database_sync_url)  # type: ignore[assignment]
        else:
            audit = AuditService()
            store = InMemorySightingStore()
            gallery = InMemoryGallery()
        enrolment = EnrolmentService(
            gallery,
            MockFaceDetector(),
            DefaultFaceQuality(),
            MockFaceEmbedder(),
            _DefaultLiveness(),
        )
        review = ReviewService(store, audit)
        cases = CaseService(store, audit)
        export = ExportService(store, audit, settings.jwt_secret)
        services = AppServices(auth, audit, store, gallery, enrolment, review, cases, export)
        if os.environ.get("SIONA_DEMO_SEED") == "1" and Path("sim/output").exists():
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
        return response

    app.state.services = services

    @app.get("/v1/health")
    def health() -> dict[str, object]:
        has_mock = any(s.model_version == "mock-0" for s in services.store._items.values())
        return {"status": "ok", "simulated_data": has_mock}

    @app.post("/v1/internal/sightings")
    def ingest_sighting(sighting: SightingEvent) -> dict[str, str]:
        if os.environ.get("ENV", settings.env) == "production":
            raise HTTPException(
                status_code=403,
                detail="Internal ingest endpoint is disabled in production",
            )
        services.store.save(sighting)
        return {"sighting_id": sighting.sighting_id, "status": "stored"}

    @app.get("/v1/layout")
    def get_layout() -> dict[str, object]:
        import json

        layout_path = Path("sim/output/factory_layout.json")
        if layout_path.exists():
            return json.loads(layout_path.read_text(encoding="utf-8"))  # type: ignore[no-any-return]
        return {"site_id": "plant-1", "zones": [], "cameras": [], "camera_edges": []}

    @app.post("/v1/auth/login")
    def login(body: LoginRequest) -> dict[str, str]:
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

    @app.get("/v1/alerts")
    def list_alerts(
        _user: AuthenticatedUser = Depends(require_roles("OPERATOR", "INVESTIGATOR")),
    ) -> dict[str, object]:
        from siona_trace.services.alerts import AlertService

        alert_svc = AlertService(
            restricted_zones={"z-stores", "z-server-room", "z-qc-lab", "z-vault"},
            zone_permissions={},
            unknown_cooldown_s=settings.unknown_alert_cooldown_s,
        )
        alerts = []
        for s in services.store._items.values():
            al = alert_svc.evaluate(s)
            if al is not None:
                alerts.append(al.model_dump(mode="json"))
            if len(alerts) >= 50:
                break
        return {"items": alerts}

    @app.get("/v1/review/queue")
    def review_queue(
        reveal: bool = False,
        user: AuthenticatedUser = Depends(require_roles("OPERATOR")),
    ) -> dict[str, object]:
        if reveal:
            services.audit.record(
                actor_id=user.user_id,
                actor_role=user.role,
                action="review.thumbnail_revealed",
            )
        items = [
            {
                "sighting_id": s.sighting_id,
                "machine_status": s.machine_status,
                "verification_state": s.verification_state,
                "display_label": "candidate"
                if s.verification_state != "VERIFIED_BY_HUMAN"
                else "verified",
                "blurred": not reveal,
                "match_score": s.match_score,
            }
            for s in services.store._items.values()
        ]
        return {"items": items}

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

    @app.post("/v1/cases")
    def create_case(
        body: CreateCaseRequest,
        user: AuthenticatedUser = Depends(require_roles("INVESTIGATOR")),
    ) -> dict[str, str]:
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

    @app.post("/v1/cases/{case_id}/submit")
    def submit_case(
        case_id: UUID,
        user: AuthenticatedUser = Depends(require_roles("INVESTIGATOR")),
    ) -> dict[str, str]:
        try:
            rec = services.cases.submit_case(case_id, actor_id=user.user_id, actor_role=user.role)
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        return {"case_id": str(rec.case_id), "status": rec.status}

    @app.post("/v1/cases/{case_id}/decision")
    def decide_case(
        case_id: UUID,
        body: CaseDecisionRequest,
        user: AuthenticatedUser = Depends(require_roles("APPROVER")),
    ) -> dict[str, str]:
        try:
            rec = services.cases.decide_case(
                case_id, approver_id=user.user_id, actor_role=user.role, decision=body.decision
            )
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        return {"case_id": str(rec.case_id), "status": rec.status}

    @app.get("/v1/cases/{case_id}/movements")
    def search_movements(
        case_id: UUID,
        person_id: UUID | None = None,
        zone_id: str | None = None,
        user: AuthenticatedUser = Depends(require_roles("INVESTIGATOR", "APPROVER")),
    ) -> dict[str, object]:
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

    @app.post("/v1/cases/{case_id}/verdict")
    def propose_verdict(
        case_id: UUID,
        body: VerdictRequest,
        user: AuthenticatedUser = Depends(require_roles("INVESTIGATOR")),
    ) -> dict[str, str]:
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

    @app.post("/v1/cases/{case_id}/verdict/signoff")
    def signoff_verdict(
        case_id: UUID,
        body: SignoffRequest,
        user: AuthenticatedUser = Depends(require_roles("APPROVER")),
    ) -> dict[str, str]:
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

```

## 
```python
"""Incident case workflow, separation of duties, and scoped movement search."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Literal
from uuid import UUID, uuid4

from siona_trace.core.errors import (
    CaseNotApprovedError,
    ForbiddenError,
    NotFoundError,
    OutOfScopeError,
    ValidationError,
)
from siona_trace.core.schemas import SightingEvent
from siona_trace.core.time import now_utc
from siona_trace.services.audit import AuditService
from siona_trace.store.sightings import InMemorySightingStore

CaseStatus = Literal[
    "DRAFT",
    "PENDING_APPROVAL",
    "APPROVED",
    "REJECTED",
    "EXPIRED",
    "VERDICT_PROPOSED",
    "CLOSED",
]


@dataclass
class CaseRecord:
    case_id: UUID
    site_id: str
    opened_by: UUID
    reason: str
    window_start: datetime
    window_end: datetime
    scope_person_ids: list[UUID] = field(default_factory=list)
    scope_zone_ids: list[str] = field(default_factory=list)
    status: CaseStatus = "DRAFT"
    expires_at: datetime | None = None
    approver_ids: list[UUID] = field(default_factory=list)
    pinned_sighting_ids: list[str] = field(default_factory=list)
    verdict_proposer_id: UUID | None = None
    verdict_reasoning: str | None = None
    verdict_evidence_ids: list[str] = field(default_factory=list)
    signed_off_by: UUID | None = None


class CaseService:
    """Manage incident cases with strict separation of duties and scope enforcement."""

    def __init__(
        self,
        store: InMemorySightingStore,
        audit: AuditService,
        *,
        long_window_days: int = 7,
    ) -> None:
        self._store = store
        self._audit = audit
        self._long_window_days = long_window_days
        self._cases: dict[UUID, CaseRecord] = {}

    def create_case(
        self,
        *,
        site_id: str,
        opened_by: UUID,
        actor_role: str,
        reason: str,
        window_start: datetime,
        window_end: datetime,
        scope_person_ids: list[UUID] | None = None,
        scope_zone_ids: list[str] | None = None,
    ) -> CaseRecord:
        if not reason.strip():
            raise ValidationError("Case reason is required.")
        if window_end <= window_start:
            raise ValidationError("window_end must be after window_start.")
        cid = uuid4()
        rec = CaseRecord(
            case_id=cid,
            site_id=site_id,
            opened_by=opened_by,
            reason=reason,
            window_start=window_start,
            window_end=window_end,
            scope_person_ids=scope_person_ids or [],
            scope_zone_ids=scope_zone_ids or [],
        )
        self._cases[cid] = rec
        self._audit.record(
            actor_id=opened_by,
            actor_role=actor_role,
            action="case.created",
            target_type="case",
            target_id=str(cid),
            case_id=cid,
        )
        return rec

    def submit_case(self, case_id: UUID, *, actor_id: UUID, actor_role: str) -> CaseRecord:
        rec = self._get(case_id)
        if rec.status != "DRAFT":
            raise ValidationError(f"Cannot submit case in status {rec.status}")
        rec.status = "PENDING_APPROVAL"
        self._audit.record(
            actor_id=actor_id,
            actor_role=actor_role,
            action="case.submitted",
            target_type="case",
            target_id=str(case_id),
            case_id=case_id,
        )
        return rec

    def decide_case(
        self,
        case_id: UUID,
        *,
        approver_id: UUID,
        actor_role: str,
        decision: Literal["APPROVE", "REJECT"],
        expires_at: datetime | None = None,
    ) -> CaseRecord:
        rec = self._get(case_id)
        if rec.opened_by == approver_id:
            raise ForbiddenError("Separation of duties: case opener cannot approve own case.")
        if rec.status != "PENDING_APPROVAL":
            raise ValidationError(f"Case is not PENDING_APPROVAL (status={rec.status})")

        if decision == "REJECT":
            rec.status = "REJECTED"
        else:
            if approver_id not in rec.approver_ids:
                rec.approver_ids.append(approver_id)
            needs_two = (rec.window_end - rec.window_start) > timedelta(days=self._long_window_days)
            if not needs_two or len(rec.approver_ids) >= 2:
                rec.status = "APPROVED"
                rec.expires_at = expires_at or (now_utc() + timedelta(days=7))

        self._audit.record(
            actor_id=approver_id,
            actor_role=actor_role,
            action=f"case.{decision.lower()}",
            target_type="case",
            target_id=str(case_id),
            case_id=case_id,
        )
        return rec

    def search_movements(
        self,
        case_id: UUID,
        *,
        actor_id: UUID,
        actor_role: str,
        person_id: UUID | None = None,
        zone_id: str | None = None,
    ) -> list[SightingEvent]:
        rec = self._get(case_id)
        if rec.status not in ("APPROVED", "VERDICT_PROPOSED"):
            raise CaseNotApprovedError(f"Case {case_id} is not APPROVED (status={rec.status})")
        if rec.expires_at is not None and rec.expires_at <= now_utc():
            rec.status = "EXPIRED"
            raise CaseNotApprovedError(f"Case {case_id} has expired.")

        if person_id is not None and rec.scope_person_ids and person_id not in rec.scope_person_ids:
            raise OutOfScopeError("Requested person_id is outside case scope.")
        if zone_id is not None and rec.scope_zone_ids and zone_id not in rec.scope_zone_ids:
            raise OutOfScopeError("Requested zone_id is outside case scope.")

        results: list[SightingEvent] = []
        for s in self._store._items.values():
            if s.site_id != rec.site_id:
                continue
            if not (rec.window_start <= s.ts_start <= rec.window_end):
                continue
            if person_id is not None and s.person_id != person_id:
                continue
            if zone_id is not None and s.zone_id != zone_id:
                continue
            results.append(s)

        results.sort(key=lambda s: s.ts_start)
        self._audit.record(
            actor_id=actor_id,
            actor_role=actor_role,
            action="case.movement_search",
            target_type="case",
            target_id=str(case_id),
            case_id=case_id,
            detail={"person_id": str(person_id) if person_id else None, "zone_id": zone_id},
        )
        return results

    def pin_evidence(
        self, case_id: UUID, *, sighting_id: str, actor_id: UUID, actor_role: str
    ) -> CaseRecord:
        rec = self._get(case_id)
        if sighting_id not in rec.pinned_sighting_ids:
            rec.pinned_sighting_ids.append(sighting_id)
        self._audit.record(
            actor_id=actor_id,
            actor_role=actor_role,
            action="case.evidence_pinned",
            target_type="sighting",
            target_id=sighting_id,
            case_id=case_id,
        )
        return rec

    def propose_verdict(
        self,
        case_id: UUID,
        *,
        proposer_id: UUID,
        actor_role: str,
        reasoning: str,
        evidence_ids: list[str],
    ) -> CaseRecord:
        rec = self._get(case_id)
        if rec.status != "APPROVED":
            raise CaseNotApprovedError("Case must be APPROVED to propose a verdict.")
        rec.verdict_proposer_id = proposer_id
        rec.verdict_reasoning = reasoning
        rec.verdict_evidence_ids = evidence_ids
        rec.status = "VERDICT_PROPOSED"
        self._audit.record(
            actor_id=proposer_id,
            actor_role=actor_role,
            action="case.verdict_proposed",
            target_type="case",
            target_id=str(case_id),
            case_id=case_id,
        )
        return rec

    def signoff_verdict(
        self,
        case_id: UUID,
        *,
        approver_id: UUID,
        actor_role: str,
        decision: Literal["SIGNOFF", "RETURN"],
    ) -> CaseRecord:
        rec = self._get(case_id)
        if rec.verdict_proposer_id == approver_id:
            raise ForbiddenError("Separation of duties: verdict proposer cannot sign off.")
        if rec.status != "VERDICT_PROPOSED":
            raise ValidationError("Case is not VERDICT_PROPOSED.")
        if decision == "SIGNOFF":
            rec.signed_off_by = approver_id
            rec.status = "CLOSED"
        else:
            rec.status = "APPROVED"
        self._audit.record(
            actor_id=approver_id,
            actor_role=actor_role,
            action=f"case.verdict_{decision.lower()}",
            target_type="case",
            target_id=str(case_id),
            case_id=case_id,
        )
        return rec

    def _get(self, case_id: UUID) -> CaseRecord:
        rec = self._cases.get(case_id)
        if rec is None:
            raise NotFoundError(f"Case not found: {case_id}")
        return rec

```

## 
```python
"""Human review service — the ONLY code path that sets VERIFIED_BY_HUMAN."""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID, uuid4

from siona_trace.core.errors import NotFoundError, ValidationError
from siona_trace.core.schemas import SightingEvent, VerificationState
from siona_trace.core.time import now_utc
from siona_trace.services.audit import AuditService
from siona_trace.store.sightings import SightingStore

ReviewDecision = Literal["CONFIRM", "REJECT", "UNKNOWN", "REASSIGN", "REOPEN"]


@dataclass(frozen=True)
class ReviewRecord:
    review_id: UUID
    sighting_id: str
    reviewer_id: UUID
    decision: ReviewDecision
    previous_state: VerificationState
    new_state: VerificationState
    new_person_id: UUID | None
    note: str | None
    created_at: datetime


class ReviewService:
    """Manage human review decisions on candidate sightings."""

    def __init__(self, store: SightingStore, audit: AuditService) -> None:
        self._store = store
        self._audit = audit
        self._history: list[ReviewRecord] = []

    def review(
        self,
        *,
        sighting_id: str,
        reviewer_id: UUID,
        reviewer_role: str,
        decision: ReviewDecision,
        note: str | None = None,
        new_person_id: UUID | None = None,
    ) -> SightingEvent:
        sighting = self._store.get(sighting_id)
        if sighting is None:
            raise NotFoundError(f"Sighting not found: {sighting_id}")

        prev_state = sighting.verification_state
        new_state: VerificationState
        updated_person = sighting.person_id

        if decision == "CONFIRM":
            if sighting.person_id is None:
                raise ValidationError("Cannot CONFIRM a sighting with no candidate person_id.")
            new_state = "VERIFIED_BY_HUMAN"
        elif decision == "REJECT":
            new_state = "REJECTED_BY_HUMAN"
        elif decision == "UNKNOWN":
            new_state = "REJECTED_BY_HUMAN"
            updated_person = None
        elif decision == "REASSIGN":
            if new_person_id is None:
                raise ValidationError("REASSIGN requires new_person_id.")
            new_state = "UNVERIFIED"
            updated_person = new_person_id
        elif decision == "REOPEN":
            new_state = "UNVERIFIED"
        else:
            raise ValidationError(f"Unsupported decision: {decision}")

        updated = sighting.model_copy(
            update={"verification_state": new_state, "person_id": updated_person}
        )
        self._store.save(updated)

        rec = ReviewRecord(
            review_id=uuid4(),
            sighting_id=sighting_id,
            reviewer_id=reviewer_id,
            decision=decision,
            previous_state=prev_state,
            new_state=new_state,
            new_person_id=new_person_id,
            note=note,
            created_at=now_utc(),
        )
        self._history.append(rec)

        self._audit.record(
            actor_id=reviewer_id,
            actor_role=reviewer_role,
            action="sighting.reviewed",
            target_type="sighting",
            target_id=sighting_id,
            detail={"decision": decision, "previous_state": prev_state, "new_state": new_state},
        )
        return updated

```

## 
```python
"""Hash-chained append-only audit log service."""

import hashlib
import json
import threading
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import UUID

from siona_trace.core.time import now_utc


@dataclass
class AuditRow:
    id: int
    ts: datetime
    actor_id: UUID | None
    actor_role: str | None
    action: str
    target_type: str | None
    target_id: str | None
    case_id: UUID | None
    detail: dict[str, Any] = field(default_factory=dict)
    ip: str | None = None
    break_glass: bool = False
    prev_hash: bytes = b""
    hash: bytes = b""


def compute_row_hash(prev_hash: bytes, row: AuditRow) -> bytes:
    """Compute SHA256(prev_hash || canonical_json(row_without_hash))."""
    payload = {
        "id": row.id,
        "ts": row.ts.isoformat(),
        "actor_id": str(row.actor_id) if row.actor_id else None,
        "actor_role": row.actor_role,
        "action": row.action,
        "target_type": row.target_type,
        "target_id": row.target_id,
        "case_id": str(row.case_id) if row.case_id else None,
        "detail": row.detail,
        "ip": row.ip,
        "break_glass": row.break_glass,
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(prev_hash + canonical).digest()


class AuditService:
    """Append-only hash-chained audit log."""

    def __init__(self) -> None:
        self._rows: list[AuditRow] = []
        self._lock = threading.Lock()

    def record(
        self,
        *,
        actor_id: UUID | None,
        actor_role: str | None,
        action: str,
        target_type: str | None = None,
        target_id: str | None = None,
        case_id: UUID | None = None,
        detail: dict[str, Any] | None = None,
        ip: str | None = None,
        break_glass: bool = False,
    ) -> AuditRow:
        with self._lock:
            prev_hash = self._rows[-1].hash if self._rows else b"\x00" * 32
            row = AuditRow(
                id=len(self._rows) + 1,
                ts=now_utc(),
                actor_id=actor_id,
                actor_role=actor_role,
                action=action,
                target_type=target_type,
                target_id=target_id,
                case_id=case_id,
                detail=detail or {},
                ip=ip,
                break_glass=break_glass,
                prev_hash=prev_hash,
            )
            row.hash = compute_row_hash(prev_hash, row)
            self._rows.append(row)
            return row

    def query(
        self,
        *,
        actor_id: UUID | None = None,
        case_id: UUID | None = None,
        action: str | None = None,
    ) -> list[AuditRow]:
        out = self._rows
        if actor_id is not None:
            out = [r for r in out if r.actor_id == actor_id]
        if case_id is not None:
            out = [r for r in out if r.case_id == case_id]
        if action is not None:
            out = [r for r in out if r.action == action]
        return list(out)

    def verify_chain(self) -> tuple[bool, int, int | None]:
        """Verify the entire hash chain. Returns (ok, checked_count, first_broken_id)."""
        prev_hash = b"\x00" * 32
        for idx, row in enumerate(self._rows, start=1):
            if row.prev_hash != prev_hash:
                return False, idx, row.id
            expected = compute_row_hash(prev_hash, row)
            if row.hash != expected:
                return False, idx, row.id
            prev_hash = row.hash
        return True, len(self._rows), None


class PostgresAuditService:
    """Multi-process safe, hash-chained audit log backed by PostgreSQL advisory locks."""

    def __init__(self, database_sync_url: str) -> None:
        from sqlalchemy import create_engine

        self._engine = create_engine(database_sync_url, pool_pre_ping=True)

    def record(
        self,
        *,
        actor_id: UUID | None,
        actor_role: str | None,
        action: str,
        target_type: str | None = None,
        target_id: str | None = None,
        case_id: UUID | None = None,
        detail: dict[str, Any] | None = None,
    ) -> int:
        from sqlalchemy import text

        with self._engine.begin() as conn:
            conn.execute(text("SELECT pg_advisory_xact_lock(hashtext('siona_audit_log'))"))
            last = conn.execute(
                text("SELECT hash FROM audit_log ORDER BY id DESC LIMIT 1")
            ).first()
            prev_hash = bytes(last[0]) if last is not None else b"\x00" * 32
            next_id = int(
                conn.execute(text("SELECT nextval('audit_log_id_seq')")).scalar_one()
            )
            ts = now_utc()
            row = AuditRow(
                id=next_id,
                ts=ts,
                actor_id=actor_id,
                actor_role=actor_role,
                action=action,
                target_type=target_type,
                target_id=target_id,
                case_id=case_id,
                detail=detail or {},
                prev_hash=prev_hash,
            )
            row_hash = compute_row_hash(prev_hash, row)
            conn.execute(
                text(
                    "INSERT INTO audit_log (id, ts, actor_id, actor_role, action, "
                    "target_type, target_id, case_id, detail, prev_hash, hash) "
                    "VALUES (:id, :ts, :actor_id, :actor_role, :action, "
                    ":target_type, :target_id, :case_id, CAST(:detail AS jsonb), :prev_hash, :hash)"
                ),
                {
                    "id": next_id,
                    "ts": ts,
                    "actor_id": str(actor_id) if actor_id else None,
                    "actor_role": actor_role,
                    "action": action,
                    "target_type": target_type,
                    "target_id": target_id,
                    "case_id": str(case_id) if case_id else None,
                    "detail": json.dumps(detail or {}),
                    "prev_hash": prev_hash,
                    "hash": row_hash,
                },
            )
            return next_id

    def verify_chain(self) -> tuple[bool, int, int | None]:
        from sqlalchemy import text

        with self._engine.connect() as conn:
            rows = conn.execute(
                text(
                    "SELECT id, ts, actor_id, actor_role, action, target_type, "
                    "target_id, case_id, detail, ip, break_glass, prev_hash, hash "
                    "FROM audit_log ORDER BY id ASC"
                )
            ).fetchall()

        prev_hash = b"\x00" * 32
        for idx, r in enumerate(rows, start=1):
            row = AuditRow(
                id=int(r[0]),
                ts=r[1],
                actor_id=UUID(str(r[2])) if r[2] else None,
                actor_role=r[3],
                action=r[4],
                target_type=r[5],
                target_id=r[6],
                case_id=UUID(str(r[7])) if r[7] else None,
                detail=dict(r[8]) if r[8] else {},
                ip=str(r[9]) if r[9] else None,
                break_glass=bool(r[10]),
                prev_hash=bytes(r[11]) if r[11] is not None else b"",
                hash=bytes(r[12]),
            )
            if row.prev_hash != prev_hash:
                return False, idx, row.id
            if row.hash != compute_row_hash(prev_hash, row):
                return False, idx, row.id
            prev_hash = row.hash
        return True, len(rows), None

```

## 
```python
"""Baseline schema per 04_DATA_AND_API_SPEC.md

Revision ID: 0001_baseline
Revises:
Create Date: 2026-12-07
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0001_baseline"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector;")
    op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto;")

    op.execute(
        """
        CREATE TABLE sites (
            site_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            timezone TEXT NOT NULL DEFAULT 'Asia/Kolkata'
        );

        CREATE TABLE departments (
            department_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            site_id TEXT REFERENCES sites,
            name TEXT NOT NULL
        );

        CREATE TABLE zones (
            zone_id TEXT PRIMARY KEY,
            site_id TEXT REFERENCES sites,
            name TEXT NOT NULL,
            sensitivity TEXT NOT NULL CHECK (sensitivity IN ('GENERAL','RESTRICTED','CRITICAL')),
            recognition_enabled BOOLEAN NOT NULL DEFAULT TRUE
        );

        CREATE TABLE zone_permissions (
            zone_id TEXT REFERENCES zones,
            department_id UUID NULL,
            person_id UUID NULL
        );

        CREATE TABLE cameras (
            camera_id TEXT PRIMARY KEY,
            site_id TEXT REFERENCES sites,
            zone_id TEXT REFERENCES zones,
            name TEXT,
            camera_class TEXT NOT NULL CHECK (camera_class IN ('ENTRANCE','CORRIDOR','AREA')),
            source_ref TEXT NOT NULL,
            readiness_score REAL,
            status TEXT NOT NULL DEFAULT 'UNKNOWN'
        );

        CREATE TABLE camera_edges (
            from_camera TEXT REFERENCES cameras,
            to_camera TEXT REFERENCES cameras,
            min_gap_s REAL NOT NULL,
            max_gap_s REAL NOT NULL,
            PRIMARY KEY (from_camera, to_camera)
        );

        CREATE TABLE persons (
            person_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            employee_code TEXT UNIQUE,
            full_name TEXT NOT NULL,
            person_type TEXT NOT NULL CHECK (person_type IN ('EMPLOYEE','VISITOR','CONTRACTOR')),
            department_id UUID REFERENCES departments,
            designation TEXT,
            host_person_id UUID NULL,
            status TEXT NOT NULL CHECK (status IN (
                'DRAFT','CONSENT_RECORDED','TEMPLATES_ACCEPTED','ACTIVE',
                'EXPIRED','WITHDRAWN','EXITED','DELETED'
            )),
            expires_at TIMESTAMPTZ NULL,
            created_at TIMESTAMPTZ DEFAULT now(),
            exited_at TIMESTAMPTZ NULL
        );

        CREATE TABLE consents (
            consent_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            person_id UUID REFERENCES persons,
            notice_version TEXT NOT NULL,
            language TEXT NOT NULL,
            given_at TIMESTAMPTZ NOT NULL,
            recorded_by UUID NOT NULL,
            withdrawn_at TIMESTAMPTZ NULL
        );

        CREATE TABLE face_templates (
            template_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            person_id UUID REFERENCES persons ON DELETE CASCADE,
            embedding vector(512) NOT NULL,
            model_version TEXT NOT NULL,
            quality REAL NOT NULL,
            created_at TIMESTAMPTZ DEFAULT now()
        );
        CREATE INDEX idx_face_templates_embedding ON face_templates USING hnsw (embedding vector_cosine_ops);

        CREATE TABLE recognition_settings (
            version INT,
            camera_class TEXT,
            t_high REAL,
            t_low REAL,
            margin REAL,
            min_quality REAL,
            changed_by UUID,
            change_reason TEXT NOT NULL,
            created_at TIMESTAMPTZ DEFAULT now(),
            PRIMARY KEY (version, camera_class)
        );

        CREATE TABLE sightings (
            sighting_id TEXT PRIMARY KEY,
            site_id TEXT,
            camera_id TEXT REFERENCES cameras,
            zone_id TEXT REFERENCES zones,
            track_id TEXT NOT NULL,
            ts_start TIMESTAMPTZ NOT NULL,
            ts_end TIMESTAMPTZ NOT NULL,
            person_id UUID NULL REFERENCES persons ON DELETE SET NULL,
            machine_status TEXT NOT NULL CHECK (machine_status IN (
                'HIGH_CANDIDATE','REVIEW_CANDIDATE','UNKNOWN','UNUSABLE_FACE'
            )),
            match_score REAL,
            runner_up_score REAL,
            face_quality REAL,
            evidence TEXT[] NOT NULL DEFAULT '{}',
            flag_conflict BOOLEAN DEFAULT FALSE,
            verification_state TEXT NOT NULL DEFAULT 'UNVERIFIED' CHECK (
                verification_state IN ('UNVERIFIED','VERIFIED_BY_HUMAN','REJECTED_BY_HUMAN')
            ),
            thumbnail_ref TEXT,
            clip_ref TEXT,
            model_version TEXT,
            settings_version INT,
            created_at TIMESTAMPTZ DEFAULT now()
        );
        CREATE INDEX idx_sightings_person_ts ON sightings (person_id, ts_start);
        CREATE INDEX idx_sightings_zone_ts ON sightings (zone_id, ts_start);
        CREATE INDEX idx_sightings_camera_ts ON sightings (camera_id, ts_start);

        CREATE TABLE sighting_reviews (
            review_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            sighting_id TEXT REFERENCES sightings,
            reviewer_id UUID NOT NULL,
            decision TEXT NOT NULL CHECK (decision IN ('CONFIRM','REJECT','UNKNOWN','REASSIGN','REOPEN')),
            new_person_id UUID NULL,
            note TEXT,
            previous_state TEXT,
            created_at TIMESTAMPTZ DEFAULT now()
        );

        CREATE TABLE journey_links (
            link_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            from_sighting TEXT REFERENCES sightings,
            to_sighting TEXT REFERENCES sightings,
            link_basis TEXT NOT NULL CHECK (link_basis IN ('face','inferred')),
            confidence REAL NOT NULL
        );

        CREATE TABLE users (
            user_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT,
            totp_secret_enc BYTEA,
            role TEXT NOT NULL CHECK (role IN (
                'ADMIN','ENROLMENT_OFFICER','OPERATOR','INVESTIGATOR','APPROVER','AUDITOR'
            )),
            site_scope TEXT[] NOT NULL,
            active BOOLEAN DEFAULT TRUE
        );

        CREATE TABLE cases (
            case_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            site_id TEXT,
            opened_by UUID REFERENCES users,
            reason TEXT NOT NULL,
            window_start TIMESTAMPTZ NOT NULL,
            window_end TIMESTAMPTZ NOT NULL,
            scope_person_ids UUID[],
            scope_zone_ids TEXT[],
            status TEXT NOT NULL CHECK (status IN (
                'DRAFT','PENDING_APPROVAL','APPROVED','REJECTED','EXPIRED','VERDICT_PROPOSED','CLOSED'
            )),
            expires_at TIMESTAMPTZ,
            created_at TIMESTAMPTZ DEFAULT now()
        );

        CREATE TABLE case_approvals (
            case_id UUID REFERENCES cases,
            approver_id UUID REFERENCES users,
            kind TEXT CHECK (kind IN ('CASE','EXPORT','VERDICT')),
            decision TEXT,
            comment TEXT,
            created_at TIMESTAMPTZ DEFAULT now()
        );

        CREATE TABLE case_evidence (
            case_id UUID REFERENCES cases,
            sighting_id TEXT REFERENCES sightings,
            pinned_by UUID,
            note TEXT,
            PRIMARY KEY (case_id, sighting_id)
        );

        CREATE TABLE case_verdicts (
            case_id UUID PRIMARY KEY REFERENCES cases,
            proposed_by UUID,
            reasoning TEXT NOT NULL,
            evidence_ids TEXT[],
            signed_off_by UUID NULL,
            signed_off_at TIMESTAMPTZ NULL
        );

        CREATE TABLE exports (
            export_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            case_id UUID REFERENCES cases,
            exported_by UUID,
            manifest_sha256 TEXT,
            includes_unverified BOOLEAN,
            created_at TIMESTAMPTZ DEFAULT now()
        );

        CREATE TABLE audit_log (
            id BIGSERIAL PRIMARY KEY,
            ts TIMESTAMPTZ NOT NULL DEFAULT now(),
            actor_id UUID NULL,
            actor_role TEXT,
            action TEXT NOT NULL,
            target_type TEXT,
            target_id TEXT,
            case_id UUID NULL,
            detail JSONB NOT NULL DEFAULT '{}'::jsonb,
            ip INET,
            break_glass BOOLEAN DEFAULT FALSE,
            prev_hash BYTEA,
            hash BYTEA NOT NULL
        );

        CREATE OR REPLACE FUNCTION prevent_audit_log_mutation()
        RETURNS TRIGGER AS $$
        BEGIN
            RAISE EXCEPTION 'audit_log is append-only; % is not allowed', TG_OP;
        END;
        $$ LANGUAGE plpgsql;

        CREATE TRIGGER trg_audit_log_immutable
        BEFORE UPDATE OR DELETE ON audit_log
        FOR EACH ROW EXECUTE FUNCTION prevent_audit_log_mutation();
        """
    )


def downgrade() -> None:
    op.execute(
        """
        DROP TRIGGER IF EXISTS trg_audit_log_immutable ON audit_log;
        DROP FUNCTION IF EXISTS prevent_audit_log_mutation();
        DROP TABLE IF EXISTS audit_log, exports, case_verdicts, case_evidence,
            case_approvals, cases, users, journey_links, sighting_reviews,
            sightings, recognition_settings, face_templates, consents,
            persons, camera_edges, cameras, zone_permissions, zones,
            departments, sites CASCADE;
        """
    )

```

## 
```python
"""Add unique constraint on audit_log.prev_hash to prevent chain forks.

Revision ID: 0002_audit_prev_hash_unique
Revises: 0001_baseline
Create Date: 2026-12-09
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0002_audit_prev_hash_unique"
down_revision: str | None = "0001_baseline"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE audit_log ADD CONSTRAINT uq_audit_log_prev_hash UNIQUE (prev_hash);"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE audit_log DROP CONSTRAINT IF EXISTS uq_audit_log_prev_hash;")

```

## 
```python
"""Enforce NOT NULL on audit_log.prev_hash so genesis row cannot fork.

Revision ID: 0003_audit_prev_hash_not_null
Revises: 0002_audit_prev_hash_unique
Create Date: 2026-12-09
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0003_audit_prev_hash_not_null"
down_revision: str | None = "0002_audit_prev_hash_unique"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        "UPDATE audit_log SET prev_hash = decode(repeat('00', 32), 'hex') WHERE prev_hash IS NULL;"
    )
    op.execute("ALTER TABLE audit_log ALTER COLUMN prev_hash SET NOT NULL;")


def downgrade() -> None:
    op.execute("ALTER TABLE audit_log ALTER COLUMN prev_hash DROP NOT NULL;")

```

## 
```python
"""Evidence export service with SHA-256 manifest and Ed25519 asymmetric signature."""

import hashlib
import json
from dataclasses import dataclass
from uuid import UUID, uuid4

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    PublicFormat,
)

from siona_trace.core.config import Settings
from siona_trace.core.time import now_utc
from siona_trace.services.audit import AuditService
from siona_trace.store.sightings import SightingStore


@dataclass(frozen=True)
class ExportPackage:
    export_id: UUID
    case_id: UUID
    manifest_json: str
    manifest_sha256: str
    signature_hex: str
    public_key_hex: str
    includes_unverified: bool


class ExportService:
    """Build hash-verified, Ed25519-signed evidence manifests for a case."""

    def __init__(self, store: SightingStore, audit: AuditService, signing_key: str) -> None:
        self._store = store
        self._audit = audit
        seed = hashlib.sha256(signing_key.encode("utf-8")).digest()
        self._private_key = Ed25519PrivateKey.from_private_bytes(seed)
        self._public_key_hex = self._private_key.public_key().public_bytes(
            Encoding.Raw, PublicFormat.Raw
        ).hex()

    def export_case_evidence(
        self,
        *,
        case_id: UUID,
        sighting_ids: list[str],
        exported_by: UUID,
        actor_role: str,
        file_bytes_map: dict[str, bytes] | None = None,
    ) -> ExportPackage:
        files_meta: list[dict[str, str]] = []
        includes_unverified = False

        for sid in sighting_ids:
            s = self._store.get(sid)
            if s is None:
                continue
            if s.verification_state != "VERIFIED_BY_HUMAN":
                includes_unverified = True
            payload_bytes = (file_bytes_map or {}).get(sid, sid.encode("utf-8"))
            file_hash = hashlib.sha256(payload_bytes).hexdigest()
            files_meta.append(
                {
                    "sighting_id": sid,
                    "verification_state": s.verification_state,
                    "sha256": file_hash,
                }
            )

        export_id = uuid4()
        manifest = {
            "export_id": str(export_id),
            "case_id": str(case_id),
            "exported_by": str(exported_by),
            "exported_at": now_utc().isoformat(),
            "includes_unverified": includes_unverified,
            "key_id": hashlib.sha256(bytes.fromhex(self._public_key_hex)).hexdigest()[:16],
            "public_key_hex": self._public_key_hex,
            "files": files_meta,
        }
        manifest_json = json.dumps(manifest, sort_keys=True, separators=(",", ":"))
        manifest_bytes = manifest_json.encode("utf-8")
        manifest_sha256 = hashlib.sha256(manifest_bytes).hexdigest()
        signature_hex = self._private_key.sign(manifest_bytes).hex()

        self._audit.record(
            actor_id=exported_by,
            actor_role=actor_role,
            action="evidence.exported",
            target_type="export",
            target_id=str(export_id),
            case_id=case_id,
            detail={"manifest_sha256": manifest_sha256, "includes_unverified": includes_unverified},
        )
        return ExportPackage(
            export_id=export_id,
            case_id=case_id,
            manifest_json=manifest_json,
            manifest_sha256=manifest_sha256,
            signature_hex=signature_hex,
            public_key_hex=self._public_key_hex,
            includes_unverified=includes_unverified,
        )


def verify_export_package(
    manifest_json: str, signature_hex: str, trusted_public_key_hex: str
) -> bool:
    """Verify an export manifest using an externally trusted Ed25519 public key."""
    pub = Ed25519PublicKey.from_public_bytes(bytes.fromhex(trusted_public_key_hex))
    pub.verify(bytes.fromhex(signature_hex), manifest_json.encode("utf-8"))
    return True


def verify_export_from_settings(
    manifest_json: str, signature_hex: str, settings: Settings
) -> bool:
    """Verify an export manifest using the trusted key derived from Settings/SecretStore."""
    seed = hashlib.sha256(settings.jwt_secret.encode("utf-8")).digest()
    trusted_pub_hex = (
        Ed25519PrivateKey.from_private_bytes(seed)
        .public_key()
        .public_bytes(Encoding.Raw, PublicFormat.Raw)
        .hex()
    )
    return verify_export_package(manifest_json, signature_hex, trusted_pub_hex)


def verify_export_with_keyring(
    manifest_json: str, signature_hex: str, trusted_keyring: dict[str, str]
) -> bool:
    """Verify an export manifest by looking up key_id in an external trusted keyring."""
    data = json.loads(manifest_json)
    key_id = str(data.get("key_id", ""))
    trusted_pub = trusted_keyring.get(key_id)
    if trusted_pub is None:
        raise KeyError(f"Untrusted or unknown export key_id: {key_id}")
    return verify_export_package(manifest_json, signature_hex, trusted_pub)

```

## 
```python
"""Identity matcher implementing TRD Section 5 (two thresholds + margin + top-N)."""

from collections import defaultdict
from dataclasses import dataclass
from uuid import UUID

import numpy as np
from numpy.typing import NDArray

from siona_trace.core.ids import new_id
from siona_trace.core.schemas import MachineStatus, SightingEvent, Tracklet
from siona_trace.identity.gallery import Gallery


@dataclass(frozen=True)
class Thresholds:
    t_high: float = 0.70
    t_low: float = 0.50
    margin: float = 0.10
    min_quality: float = 0.40
    top_n: int = 3


def cosine_similarity(a: NDArray[np.float32], b: NDArray[np.float32]) -> float:
    """Compute cosine similarity between two L2-normalised vectors."""
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0.0:
        return 0.0
    return float(np.dot(a, b) / denom)


class Matcher:
    """Match tracklet face embeddings against the gallery.

    Never sets VERIFIED_BY_HUMAN; all outputs are candidates with verification_state='UNVERIFIED'.
    """

    def __init__(
        self, gallery: Gallery, model_version: str = "face-dev-0", settings_version: int = 1
    ) -> None:
        self._gallery = gallery
        self._model_version = model_version
        self._settings_version = settings_version

    def match_tracklet(
        self,
        tracklet: Tracklet,
        face_embeddings: list[NDArray[np.float32]],
        *,
        site_id: str,
        zone_id: str,
        thresholds: Thresholds,
    ) -> SightingEvent:
        if not tracklet.faces or not face_embeddings:
            return SightingEvent(
                sighting_id=new_id("s"),
                site_id=site_id,
                camera_id=tracklet.camera_id,
                zone_id=zone_id,
                track_id=tracklet.track_id,
                ts_start=tracklet.ts_start,
                ts_end=tracklet.ts_end,
                person_id=None,
                machine_status="UNUSABLE_FACE",
                match_score=None,
                runner_up_score=None,
                face_quality=None,
                evidence=[],
                verification_state="UNVERIFIED",
                clip_ref=tracklet.clip_ref,
                model_version=self._model_version,
                settings_version=self._settings_version,
            )

        templates = self._gallery.all_templates()
        per_person_scores: dict[UUID, list[float]] = defaultdict(list)

        for emb in face_embeddings:
            # Per identity, take max similarity across that person's templates for this face
            face_best_by_person: dict[UUID, float] = {}
            for tmpl in templates:
                sim = cosine_similarity(emb, tmpl.embedding)
                prev = face_best_by_person.get(tmpl.person_id)
                if prev is None or sim > prev:
                    face_best_by_person[tmpl.person_id] = sim
            for pid, score in face_best_by_person.items():
                per_person_scores[pid].append(score)

        # Aggregate across faces by mean of top-N
        aggregated: list[tuple[UUID, float]] = []
        for pid, scores in per_person_scores.items():
            top_scores = sorted(scores, reverse=True)[: thresholds.top_n]
            aggregated.append((pid, sum(top_scores) / len(top_scores)))

        aggregated.sort(key=lambda x: x[1], reverse=True)

        best_pid: UUID | None = aggregated[0][0] if aggregated else None
        best_score: float = aggregated[0][1] if aggregated else 0.0
        runner_up_score: float = aggregated[1][1] if len(aggregated) > 1 else 0.0

        status: MachineStatus
        if (
            best_pid is not None
            and best_score >= thresholds.t_high
            and (best_score - runner_up_score) >= thresholds.margin
        ):
            status = "HIGH_CANDIDATE"
        elif best_pid is not None and best_score >= thresholds.t_low:
            status = "REVIEW_CANDIDATE"
        else:
            status = "UNKNOWN"
            best_pid = None

        best_quality = max(f.quality for f in tracklet.faces)

        return SightingEvent(
            sighting_id=new_id("s"),
            site_id=site_id,
            camera_id=tracklet.camera_id,
            zone_id=zone_id,
            track_id=tracklet.track_id,
            ts_start=tracklet.ts_start,
            ts_end=tracklet.ts_end,
            person_id=best_pid,
            machine_status=status,
            match_score=round(best_score, 4) if aggregated else None,
            runner_up_score=round(runner_up_score, 4) if len(aggregated) > 1 else None,
            face_quality=best_quality,
            evidence=["face"],
            verification_state="UNVERIFIED",
            clip_ref=tracklet.clip_ref,
            model_version=self._model_version,
            settings_version=self._settings_version,
        )

```

## 
```python
"""Door-event fusion: agreement raises evidence, disagreement sets flag_conflict."""

from datetime import timedelta
from uuid import UUID

from siona_trace.core.schemas import DoorEvent, SightingEvent


def fuse_door_events(
    sighting: SightingEvent,
    door_events: list[DoorEvent],
    employee_code_to_person_id: dict[str, UUID],
    *,
    door_to_camera_ids: dict[str, set[str]] | None = None,
    window_s: float = 5.0,
) -> SightingEvent:
    """Fuse door swipe events within +/- window_s of sighting.ts_start.

    - Agreement (same person_id): adds 'door_event' to evidence.
    - Disagreement (different person_id): sets flag_conflict=True.
    """
    if sighting.person_id is None:
        return sighting

    delta = timedelta(seconds=window_s)
    evidence = list(sighting.evidence)
    flag_conflict = sighting.flag_conflict

    for ev in door_events:
        if ev.site_id != sighting.site_id or ev.result != "GRANTED":
            continue
        if door_to_camera_ids is not None and sighting.camera_id not in door_to_camera_ids.get(
            ev.door_id, set()
        ):
            continue
        if abs(ev.ts - sighting.ts_start) <= delta:
            swipe_pid = employee_code_to_person_id.get(ev.employee_code)
            if swipe_pid == sighting.person_id:
                if "door_event" not in evidence:
                    evidence.append("door_event")
            elif swipe_pid is not None:
                flag_conflict = True

    return sighting.model_copy(update={"evidence": evidence, "flag_conflict": flag_conflict})

```

## 
```python
"""Topology-based multi-camera journey linker (face vs inferred)."""

from dataclasses import dataclass
from typing import Literal
from uuid import UUID, uuid4

from siona_trace.core.schemas import SightingEvent


@dataclass(frozen=True)
class CameraEdge:
    from_camera: str
    to_camera: str
    min_gap_s: float
    max_gap_s: float


@dataclass(frozen=True)
class JourneyLink:
    link_id: UUID
    from_sighting: str
    to_sighting: str
    link_basis: Literal["face", "inferred"]
    confidence: float


class JourneyLinker:
    """Link sightings across adjacent cameras using topology, timing, and face/body evidence."""

    def link(
        self,
        sightings: list[SightingEvent],
        edges: list[CameraEdge],
    ) -> list[JourneyLink]:
        ordered = sorted(sightings, key=lambda s: s.ts_start)
        edge_map = {(e.from_camera, e.to_camera): e for e in edges}
        links: list[JourneyLink] = []

        for i, s_from in enumerate(ordered):
            for s_to in ordered[i + 1 :]:
                edge = edge_map.get((s_from.camera_id, s_to.camera_id))
                if edge is None:
                    continue
                gap_s = (s_to.ts_start - s_from.ts_end).total_seconds()
                if not (edge.min_gap_s <= gap_s <= edge.max_gap_s):
                    continue

                if s_from.person_id is not None and s_from.person_id == s_to.person_id:
                    links.append(
                        JourneyLink(
                            link_id=uuid4(),
                            from_sighting=s_from.sighting_id,
                            to_sighting=s_to.sighting_id,
                            link_basis="face",
                            confidence=min(s_from.match_score or 0.5, s_to.match_score or 0.5),
                        )
                    )
                elif s_from.person_id is not None and s_to.person_id is None:
                    # Topology + timing continuity without direct face match -> inferred
                    links.append(
                        JourneyLink(
                            link_id=uuid4(),
                            from_sighting=s_from.sighting_id,
                            to_sighting=s_to.sighting_id,
                            link_basis="inferred",
                            confidence=0.5,
                        )
                    )
        return links

```

## 
```python
"""Zone-exclusion enforcement at ingestion (Hard Rule 4)."""

from collections.abc import Iterator

from siona_trace.core.logging import get_logger
from siona_trace.ingest.interfaces import SampledFrame

logger = get_logger(__name__)


def filter_excluded_zones(
    frames: Iterator[SampledFrame],
    excluded_zones: set[str],
) -> Iterator[SampledFrame]:
    """Drop frames from excluded zones at ingestion; nothing is stored."""
    for frame in frames:
        if frame.zone_id in excluded_zones:
            logger.debug(
                "frame_dropped_excluded_zone",
                camera_id=frame.camera_id,
                zone_id=frame.zone_id,
            )
            continue
        yield frame

```

## 
```python
"""Per-camera IoU tracker (ByteTrack-style) producing stable track_ids."""

from dataclasses import dataclass

from siona_trace.core.ids import new_id
from siona_trace.perception.interfaces import DetectedFace, Tracker, TrackState


def _iou(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> float:
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    iw, ih = max(0.0, ix2 - ix1), max(0.0, iy2 - iy1)
    inter = iw * ih
    if inter <= 0.0:
        return 0.0
    area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
    area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
    union = area_a + area_b - inter
    return inter / union if union > 0.0 else 0.0


@dataclass
class _ActiveTrack:
    track_id: str
    bbox: tuple[float, float, float, float]
    confidence: float
    age: int = 1
    missed: int = 0


class IoUTracker(Tracker):
    """Simple per-camera IoU tracker with max_missed frames before closing."""

    def __init__(self, iou_threshold: float = 0.3, max_missed: int = 5) -> None:
        self._iou_threshold = iou_threshold
        self._max_missed = max_missed
        self._tracks: dict[str, _ActiveTrack] = {}
        self._closed: list[str] = []

    def update(self, detections: list[DetectedFace]) -> list[TrackState]:
        matched_tracks: set[str] = set()
        active_states: list[TrackState] = []

        for det in detections:
            best_id: str | None = None
            best_iou = self._iou_threshold
            for tid, trk in self._tracks.items():
                if tid in matched_tracks:
                    continue
                score = _iou(trk.bbox, det.bbox)
                if score >= best_iou:
                    best_iou = score
                    best_id = tid

            if best_id is not None:
                trk = self._tracks[best_id]
                trk.bbox = det.bbox
                trk.confidence = det.confidence
                trk.age += 1
                trk.missed = 0
                matched_tracks.add(best_id)
                active_states.append(
                    TrackState(
                        track_id=trk.track_id,
                        bbox=trk.bbox,
                        confidence=trk.confidence,
                        age=trk.age,
                    )
                )
            else:
                tid = new_id("t")
                trk = _ActiveTrack(track_id=tid, bbox=det.bbox, confidence=det.confidence)
                self._tracks[tid] = trk
                matched_tracks.add(tid)
                active_states.append(
                    TrackState(track_id=tid, bbox=det.bbox, confidence=det.confidence, age=1)
                )

        to_close: list[str] = []
        for tid, trk in self._tracks.items():
            if tid not in matched_tracks:
                trk.missed += 1
                if trk.missed > self._max_missed:
                    to_close.append(tid)

        for tid in to_close:
            del self._tracks[tid]
            self._closed.append(tid)

        # Heavy-overlap guard: if two active tracks overlap >= 0.5 IoU, close both and restart
        # so two people's faces never mix into one tracklet.
        active_ids = [s.track_id for s in active_states]
        overlap_close: set[str] = set()
        for i in range(len(active_states)):
            for j in range(i + 1, len(active_states)):
                if _iou(active_states[i].bbox, active_states[j].bbox) >= 0.5:
                    overlap_close.add(active_ids[i])
                    overlap_close.add(active_ids[j])
        for tid in overlap_close:
            if tid in self._tracks:
                del self._tracks[tid]
                self._closed.append(tid)

        return active_states

    def pop_closed_tracks(self) -> list[str]:
        closed = list(self._closed)
        self._closed.clear()
        return closed

```

## 
```python
"""Tracklet builder accumulating top-K faces by quality per track."""

from dataclasses import dataclass, field
from datetime import datetime

import numpy as np
from numpy.typing import NDArray

from siona_trace.core.schemas import Tracklet, TrackletFace


def split_impure_tracklet(
    embeddings: list[NDArray[np.float32]],
    *,
    sim_threshold: float = 0.35,
) -> list[list[int]]:
    """Split a tracklet's face indices when consecutive embeddings disagree."""
    if not embeddings:
        return []
    groups: list[list[int]] = [[0]]
    for idx in range(1, len(embeddings)):
        a, b = embeddings[idx - 1], embeddings[idx]
        denom = float(np.linalg.norm(a) * np.linalg.norm(b))
        sim = float(np.dot(a, b) / denom) if denom > 0 else 0.0
        if sim < sim_threshold:
            groups.append([idx])
        else:
            groups[-1].append(idx)
    return groups


@dataclass
class _TrackBuffer:
    track_id: str
    camera_id: str
    ts_start: datetime
    ts_end: datetime
    faces: list[TrackletFace] = field(default_factory=list)


class TrackletBuilder:
    """Accumulate faces per active track and keep top-K by quality."""

    def __init__(self, top_k: int = 5) -> None:
        self._top_k = top_k
        self._buffers: dict[str, _TrackBuffer] = {}

    def add_observation(
        self,
        track_id: str,
        camera_id: str,
        ts: datetime,
        face: TrackletFace | None = None,
    ) -> None:
        buf = self._buffers.get(track_id)
        if buf is None:
            buf = _TrackBuffer(
                track_id=track_id,
                camera_id=camera_id,
                ts_start=ts,
                ts_end=ts,
            )
            self._buffers[track_id] = buf
        else:
            if ts < buf.ts_start:
                buf.ts_start = ts
            if ts > buf.ts_end:
                buf.ts_end = ts

        if face is not None:
            buf.faces.append(face)
            buf.faces.sort(key=lambda f: f.quality, reverse=True)
            if len(buf.faces) > self._top_k:
                buf.faces = buf.faces[: self._top_k]

    def close_tracklet(self, track_id: str) -> Tracklet | None:
        buf = self._buffers.pop(track_id, None)
        if buf is None:
            return None
        return Tracklet(
            track_id=buf.track_id,
            camera_id=buf.camera_id,
            ts_start=buf.ts_start,
            ts_end=buf.ts_end,
            faces=buf.faces,
        )

    def flush_all(self) -> list[Tracklet]:
        return [
            Tracklet(
                track_id=buf.track_id,
                camera_id=buf.camera_id,
                ts_start=buf.ts_start,
                ts_end=buf.ts_end,
                faces=buf.faces,
            )
            for buf in self._buffers.values()
        ]

```

## 
```python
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
        model_version: str = "face-dev-0",
    ) -> None:
        self._gallery = gallery
        self._detector = detector
        self._quality_gate = quality_gate
        self._embedder = embedder
        self._liveness = liveness
        self._min_templates = min_templates
        self._duplicate_threshold = duplicate_threshold
        self._model_version = model_version
        self._persons: dict[UUID, PersonRecord] = {}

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

            emb = self._embedder.embed(crop)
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
        if not rec.consent_recorded:
            raise ValidationError("Cannot activate without consent.")
        if rec.template_count < self._min_templates:
            raise ValidationError(
                f"Cannot activate: {rec.template_count}/{self._min_templates} templates accepted."
            )
        rec.status = "ACTIVE"
        logger.info("enrolment_activated", person_id=str(person_id))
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

```

## 
```python
"""Retention and deletion jobs (no PII in audit logs)."""

from datetime import datetime, timedelta

from siona_trace.core.time import now_utc
from siona_trace.services.audit import AuditService
from siona_trace.services.enrolment import EnrolmentService
from siona_trace.store.sightings import InMemorySightingStore


class RetentionService:
    """Purge expired sightings and expired visitor templates."""

    def __init__(
        self,
        store: InMemorySightingStore,
        enrolment: EnrolmentService,
        audit: AuditService,
        *,
        sighting_retention_days: int = 90,
    ) -> None:
        self._store = store
        self._enrolment = enrolment
        self._audit = audit
        self._sighting_retention_days = sighting_retention_days

    def run_purge(self, as_of: datetime | None = None) -> dict[str, int]:
        now = as_of or now_utc()
        cutoff = now - timedelta(days=self._sighting_retention_days)

        expired_sids = [sid for sid, s in self._store._items.items() if s.ts_end < cutoff]
        for sid in expired_sids:
            del self._store._items[sid]

        expired_visitors = self._enrolment.expire_visitors(as_of=now)

        self._audit.record(
            actor_id=None,
            actor_role="SYSTEM",
            action="retention.purged",
            detail={
                "sightings_deleted": len(expired_sids),
                "visitors_expired": expired_visitors,
            },
        )
        return {
            "sightings_deleted": len(expired_sids),
            "visitors_expired": expired_visitors,
        }

```

## 
```python
"""PostgreSQL SightingStore implementation."""

from uuid import UUID

from sqlalchemy import create_engine, text

from siona_trace.core.schemas import SightingEvent
from siona_trace.store.sightings import SightingStore

_SELECT_COLS = (
    "sighting_id, site_id, camera_id, zone_id, track_id, ts_start, ts_end, "
    "person_id, machine_status, match_score, runner_up_score, face_quality, "
    "evidence, flag_conflict, verification_state, thumbnail_ref, clip_ref, "
    "model_version, settings_version"
)


class PostgresSightingStore(SightingStore):
    """Production PostgreSQL-backed SightingStore."""

    def __init__(self, database_sync_url: str) -> None:
        self._engine = create_engine(database_sync_url, pool_pre_ping=True)

    def save(self, sighting: SightingEvent) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                text(
                    """
                    INSERT INTO sightings (
                        sighting_id, site_id, camera_id, zone_id, track_id,
                        ts_start, ts_end, person_id, machine_status, match_score,
                        runner_up_score, face_quality, evidence, flag_conflict,
                        verification_state, thumbnail_ref, clip_ref, model_version, settings_version
                    ) VALUES (
                        :sighting_id, :site_id, :camera_id, :zone_id, :track_id,
                        :ts_start, :ts_end, :person_id, :machine_status, :match_score,
                        :runner_up_score, :face_quality, :evidence, :flag_conflict,
                        :verification_state, :thumbnail_ref, :clip_ref,
                        :model_version, :settings_version
                    )
                    ON CONFLICT (sighting_id) DO UPDATE SET
                        verification_state = EXCLUDED.verification_state,
                        person_id = EXCLUDED.person_id
                    """
                ),
                {
                    "sighting_id": sighting.sighting_id,
                    "site_id": sighting.site_id,
                    "camera_id": sighting.camera_id,
                    "zone_id": sighting.zone_id,
                    "track_id": sighting.track_id,
                    "ts_start": sighting.ts_start,
                    "ts_end": sighting.ts_end,
                    "person_id": str(sighting.person_id) if sighting.person_id else None,
                    "machine_status": sighting.machine_status,
                    "match_score": sighting.match_score,
                    "runner_up_score": sighting.runner_up_score,
                    "face_quality": sighting.face_quality,
                    "evidence": sighting.evidence,
                    "flag_conflict": sighting.flag_conflict,
                    "verification_state": sighting.verification_state,
                    "thumbnail_ref": sighting.thumbnail_ref,
                    "clip_ref": sighting.clip_ref,
                    "model_version": sighting.model_version,
                    "settings_version": sighting.settings_version,
                },
            )

    def get(self, sighting_id: str) -> SightingEvent | None:
        with self._engine.connect() as conn:
            row = (
                conn.execute(
                    text(f"SELECT {_SELECT_COLS} FROM sightings WHERE sighting_id = :sid"),
                    {"sid": sighting_id},
                )
                .mappings()
                .first()
            )
        if row is None:
            return None
        return SightingEvent(**dict(row))

    def list_by_person(self, person_id: UUID) -> list[SightingEvent]:
        with self._engine.connect() as conn:
            rows = (
                conn.execute(
                    text(
                        f"SELECT {_SELECT_COLS} FROM sightings "
                        "WHERE person_id = :pid ORDER BY ts_start"
                    ),
                    {"pid": str(person_id)},
                )
                .mappings()
                .all()
            )
        return [SightingEvent(**dict(r)) for r in rows]

```

## 
```python
"""PostgreSQL + pgvector Gallery implementation."""

from uuid import UUID

import numpy as np
from sqlalchemy import create_engine, text

from siona_trace.identity.gallery import Gallery, GalleryTemplate


class PgVectorGallery(Gallery):
    """Production pgvector-backed gallery."""

    def __init__(self, database_sync_url: str) -> None:
        self._engine = create_engine(database_sync_url, pool_pre_ping=True)

    def add_template(self, template: GalleryTemplate) -> None:
        vec_str = "[" + ",".join(f"{x:.6f}" for x in template.embedding.tolist()) + "]"
        with self._engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO face_templates "
                    "(template_id, person_id, embedding, model_version, quality) "
                    "VALUES (:tid, :pid, CAST(:emb AS vector), :mv, :q)"
                ),
                {
                    "tid": str(template.template_id),
                    "pid": str(template.person_id),
                    "emb": vec_str,
                    "mv": template.model_version,
                    "q": template.quality,
                },
            )

    def remove_person(self, person_id: UUID) -> int:
        with self._engine.begin() as conn:
            res = conn.execute(
                text("DELETE FROM face_templates WHERE person_id = :pid"),
                {"pid": str(person_id)},
            )
            return int(res.rowcount or 0)

    def all_templates(self) -> list[GalleryTemplate]:
        with self._engine.connect() as conn:
            rows = conn.execute(
                text(
                    "SELECT template_id, person_id, embedding::text, "
                    "model_version, quality FROM face_templates"
                )
            ).fetchall()
        out: list[GalleryTemplate] = []
        for tid, pid, emb_text, mv, q in rows:
            vals = [float(v) for v in str(emb_text).strip("[]").split(",")]
            out.append(
                GalleryTemplate(
                    template_id=UUID(str(tid)),
                    person_id=UUID(str(pid)),
                    embedding=np.array(vals, dtype=np.float32),
                    model_version=str(mv),
                    quality=float(str(q)),
                )
            )
        return out

```

## 
```ts
export type Role =
  | "ADMIN"
  | "ENROLMENT_OFFICER"
  | "OPERATOR"
  | "INVESTIGATOR"
  | "APPROVER"
  | "AUDITOR";

export interface ReviewItem {
  sighting_id: string;
  machine_status: "HIGH_CANDIDATE" | "REVIEW_CANDIDATE" | "UNKNOWN" | "UNUSABLE_FACE";
  verification_state: "UNVERIFIED" | "VERIFIED_BY_HUMAN" | "REJECTED_BY_HUMAN";
  display_label: string;
  blurred: boolean;
  match_score: number | null;
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {},
  token?: string | null
): Promise<T> {
  const headers = new Headers(options.headers);
  if (!headers.has("Content-Type") && options.body) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  const res = await fetch(path, { ...options, headers });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail ?? err.error?.message ?? "Request failed");
  }
  return (await res.json()) as T;
}

```

## 
```tsx
import { createContext, useContext, useState, type ReactNode } from "react";
import type { Role } from "../api/client";

interface AuthState {
  token: string | null;
  username: string | null;
  role: Role | null;
  setSession: (token: string, username: string, role: Role) => void;
  logout: () => void;
}

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(null);
  const [username, setUsername] = useState<string | null>(null);
  const [role, setRole] = useState<Role | null>(null);

  const setSession = (t: string, u: string, r: Role) => {
    setToken(t);
    setUsername(u);
    setRole(r);
  };

  const logout = () => {
    setToken(null);
    setUsername(null);
    setRole(null);
  };

  return (
    <AuthContext.Provider value={{ token, username, role, setSession, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}

```

## 
```tsx
import { useEffect, useState } from "react";
import { apiFetch, type ReviewItem } from "../api/client";
import { useAuth } from "../auth/AuthContext";

export function ReviewQueuePage() {
  const { token } = useAuth();
  const [items, setItems] = useState<ReviewItem[]>([]);
  const [reveal, setReveal] = useState(false);
  const [selectedIdx, setSelectedIdx] = useState(0);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  async function loadQueue(revealFaces: boolean) {
    if (!token) return;
    const data = await apiFetch<{ items: ReviewItem[] }>(
      `/v1/review/queue?reveal=${revealFaces}`,
      {},
      token
    );
    setItems(data.items);
  }

  useEffect(() => {
    void loadQueue(reveal);
  }, [token, reveal]);

  async function submitDecision(decision: "CONFIRM" | "REJECT" | "UNKNOWN") {
    const current = items[selectedIdx];
    if (!current || !token) return;
    await apiFetch(
      `/v1/sightings/${current.sighting_id}/review`,
      { method: "POST", body: JSON.stringify({ decision }) },
      token
    );
    setStatusMsg(`Recorded ${decision} for ${current.sighting_id}`);
    await loadQueue(reveal);
  }

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.key === "c" || e.key === "C") void submitDecision("CONFIRM");
      if (e.key === "r" || e.key === "R") void submitDecision("REJECT");
      if (e.key === "u" || e.key === "U") void submitDecision("UNKNOWN");
      if (e.key === "n" || e.key === "N") {
        setSelectedIdx((i) => Math.min(items.length - 1, i + 1));
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold">Review Queue</h1>
          <p className="text-xs text-slate-400">
            Shortcuts: [C] Confirm · [R] Reject · [U] Unknown · [N] Next
          </p>
        </div>
        <button
          onClick={() => setReveal((v) => !v)}
          className="rounded border border-slate-700 px-3 py-1.5 text-sm hover:bg-slate-800"
        >
          {reveal ? "Blur Faces" : "Reveal Faces (Audited)"}
        </button>
      </div>
      {statusMsg && <p className="rounded bg-slate-800 p-2 text-sm text-sky-300">{statusMsg}</p>}
      <div className="grid gap-3 md:grid-cols-2">
        {items.map((item, idx) => (
          <div
            key={item.sighting_id}
            onClick={() => setSelectedIdx(idx)}
            className={`rounded-lg border p-4 ${
              idx === selectedIdx ? "border-sky-500 bg-slate-900" : "border-slate-800 bg-slate-900/50"
            }`}
          >
            <div className="flex items-center justify-between">
              <span className="font-mono text-sm">{item.sighting_id}</span>
              <span
                className={`rounded px-2 py-0.5 text-xs font-medium ${
                  item.verification_state === "UNVERIFIED"
                    ? "bg-amber-950 text-amber-300"
                    : "bg-emerald-950 text-emerald-300"
                }`}
              >
                {item.verification_state === "UNVERIFIED" ? "Unverified" : item.verification_state}
              </span>
            </div>
            <div className="mt-2 flex items-center gap-3">
              <div
                className={`flex h-16 w-16 items-center justify-center rounded bg-slate-800 text-xs ${
                  item.blurred ? "blur-sm" : ""
                }`}
              >
                {item.display_label}
              </div>
              <div className="text-sm text-slate-300">
                <div>Status: {item.machine_status}</div>
                <div>Score: {item.match_score ?? "N/A"}</div>
              </div>
            </div>
            <div className="mt-3 flex gap-2">
              <button
                onClick={() => void submitDecision("CONFIRM")}
                className="rounded bg-emerald-700 px-2.5 py-1 text-xs hover:bg-emerald-600"
              >
                Confirm (C)
              </button>
              <button
                onClick={() => void submitDecision("REJECT")}
                className="rounded bg-rose-700 px-2.5 py-1 text-xs hover:bg-rose-600"
              >
                Reject (R)
              </button>
              <button
                onClick={() => void submitDecision("UNKNOWN")}
                className="rounded bg-slate-700 px-2.5 py-1 text-xs hover:bg-slate-600"
              >
                Unknown (U)
              </button>
            </div>
          </div>
        ))}
        {items.length === 0 && (
          <p className="text-sm text-slate-400">No sightings in review queue.</p>
        )}
      </div>
    </div>
  );
}

```
