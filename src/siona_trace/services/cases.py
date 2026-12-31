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
from siona_trace.services.audit import AuditLog
from siona_trace.store.sightings import SightingStore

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
        store: SightingStore,
        audit: AuditLog,
        *,
        long_window_days: int = 7,
        case_repo: object | None = None,
    ) -> None:
        self._store = store
        self._audit = audit
        self._long_window_days = long_window_days
        self._cases: dict[UUID, CaseRecord] = {}
        self._case_repo = case_repo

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

        results = self._store.list_window(
            site_id=rec.site_id,
            window_start=rec.window_start,
            window_end=rec.window_end,
            person_id=person_id,
            zone_id=zone_id,
        )
        # Always intersect with case scope (never return out-of-scope sightings)
        if rec.scope_person_ids:
            results = [s for s in results if s.person_id in rec.scope_person_ids]
        if rec.scope_zone_ids:
            results = [s for s in results if s.zone_id in rec.scope_zone_ids]
        # Exclude human-rejected matches from the person's movement timeline
        results = [s for s in results if s.verification_state != "REJECTED_BY_HUMAN"]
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
        self._validate_verdict_evidence(rec, evidence_ids)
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
            self._validate_verdict_evidence(rec, rec.verdict_evidence_ids)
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

    def _validate_verdict_evidence(self, rec: CaseRecord, evidence_ids: list[str]) -> None:
        """Shared proof check for verdict proposal and sign-off."""
        for eid in evidence_ids:
            sighting = self._store.get(eid)
            if sighting is None:
                raise ValidationError(f"Evidence sighting not found: {eid}")
            if sighting.site_id != rec.site_id:
                raise OutOfScopeError(f"Evidence sighting {eid} is outside case site.")
            if sighting.ts_end < rec.window_start or sighting.ts_start > rec.window_end:
                raise OutOfScopeError(f"Evidence sighting {eid} is outside case time window.")
            if rec.scope_zone_ids and sighting.zone_id not in rec.scope_zone_ids:
                raise OutOfScopeError(f"Evidence sighting {eid} is outside case zone scope.")
            if rec.scope_person_ids and sighting.person_id not in rec.scope_person_ids:
                raise OutOfScopeError(f"Evidence sighting {eid} is outside case person scope.")
            if sighting.verification_state != "VERIFIED_BY_HUMAN":
                raise ValidationError(
                    f"Evidence sighting {eid} must be VERIFIED_BY_HUMAN "
                    f"(got {sighting.verification_state})."
                )

    def _get(self, case_id: UUID) -> CaseRecord:
        rec = self._cases.get(case_id)
        if rec is None:
            raise NotFoundError(f"Case not found: {case_id}")
        return rec
