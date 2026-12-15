"""Human review service — the ONLY code path that sets VERIFIED_BY_HUMAN."""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID, uuid4

from siona_trace.core.errors import ConflictError, NotFoundError, ValidationError
from siona_trace.core.schemas import SightingEvent, VerificationState
from siona_trace.core.time import now_utc
from siona_trace.services.audit import AuditLog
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

    def __init__(
        self,
        store: SightingStore,
        audit: AuditLog,
        review_repo: object | None = None,
    ) -> None:
        self._store = store
        self._audit = audit
        self._history: list[ReviewRecord] = []
        self._review_repo = review_repo

    def review(
        self,
        *,
        sighting_id: str,
        reviewer_id: UUID,
        reviewer_role: str,
        decision: ReviewDecision,
        note: str | None = None,
        new_person_id: UUID | None = None,
        expected_state: VerificationState | None = None,
    ) -> SightingEvent:
        sighting = self._store.get(sighting_id)
        if sighting is None:
            raise NotFoundError(f"Sighting not found: {sighting_id}")
        if expected_state is not None and sighting.verification_state != expected_state:
            raise ConflictError(
                f"Sighting {sighting_id} is in state {sighting.verification_state}, "
                f"expected {expected_state}."
            )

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

        self._store.update_review(
            sighting_id,
            verification_state=new_state,
            person_id=updated_person,
        )
        updated = sighting.model_copy(
            update={"verification_state": new_state, "person_id": updated_person}
        )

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
