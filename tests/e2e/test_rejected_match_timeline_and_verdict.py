from __future__ import annotations

from datetime import timedelta
from uuid import uuid4

import pytest

from siona_trace.core.errors import OutOfScopeError, ValidationError
from siona_trace.core.schemas import SightingEvent
from siona_trace.core.time import now_utc
from siona_trace.services.audit import AuditService
from siona_trace.services.cases import CaseService
from siona_trace.services.review import ReviewService
from siona_trace.store.sightings import InMemorySightingStore


def test_rejected_match_drops_from_timeline_and_blocked_from_verdict() -> None:
    store = InMemorySightingStore()
    audit = AuditService()
    review = ReviewService(store, audit)
    cases = CaseService(store, audit)

    p1 = uuid4()
    inv = uuid4()
    approver = uuid4()
    operator = uuid4()
    t0 = now_utc()

    s_good = SightingEvent(
        sighting_id="s_verified_1",
        site_id="plant-1",
        camera_id="cam-01",
        zone_id="z-stores",
        track_id="t1",
        ts_start=t0,
        ts_end=t0,
        person_id=p1,
        machine_status="HIGH_CANDIDATE",
        match_score=0.72,
        model_version="m",
        settings_version=1,
    )
    s_bad = SightingEvent(
        sighting_id="s_rejected_1",
        site_id="plant-1",
        camera_id="cam-02",
        zone_id="z-stores",
        track_id="t2",
        ts_start=t0 + timedelta(minutes=2),
        ts_end=t0 + timedelta(minutes=2),
        person_id=p1,
        machine_status="HIGH_CANDIDATE",
        match_score=0.61,
        model_version="m",
        settings_version=1,
    )
    store.save(s_good)
    store.save(s_bad)

    # Human reviewer confirms s_good and rejects s_bad
    review.review(
        sighting_id="s_verified_1",
        reviewer_id=operator,
        reviewer_role="OPERATOR",
        decision="CONFIRM",
    )
    review.review(
        sighting_id="s_rejected_1",
        reviewer_id=operator,
        reviewer_role="OPERATOR",
        decision="REJECT",
        note="Lookalike, different height/jacket",
    )

    # Review history still keeps the rejected record
    assert any(
        r.sighting_id == "s_rejected_1" and r.decision == "REJECT" for r in review._history
    )

    # Open & approve case for p1
    c = cases.create_case(
        site_id="plant-1",
        opened_by=inv,
        actor_role="INVESTIGATOR",
        reason="Stores tailgating reconstruction",
        window_start=t0 - timedelta(minutes=10),
        window_end=t0 + timedelta(minutes=10),
        scope_person_ids=[p1],
        scope_zone_ids=["z-stores"],
    )
    cases.submit_case(c.case_id, actor_id=inv, actor_role="INVESTIGATOR")
    cases.decide_case(c.case_id, approver_id=approver, actor_role="APPROVER", decision="APPROVE")

    # Timeline must NOT include the rejected sighting
    timeline = cases.search_movements(c.case_id, actor_id=inv, actor_role="INVESTIGATOR")
    assert [s.sighting_id for s in timeline] == ["s_verified_1"]

    # Verdict citing the rejected sighting must fail
    with pytest.raises(ValidationError):
        cases.propose_verdict(
            c.case_id,
            proposer_id=inv,
            actor_role="INVESTIGATOR",
            reasoning="Attempt to cite rejected match",
            evidence_ids=["s_rejected_1"],
        )

    # Verdict citing the verified sighting succeeds
    proposed = cases.propose_verdict(
        c.case_id,
        proposer_id=inv,
        actor_role="INVESTIGATOR",
        reasoning="Supported by confirmed sighting",
        evidence_ids=["s_verified_1"],
    )
    assert proposed.status == "VERDICT_PROPOSED"
    assert proposed.verdict_evidence_ids == ["s_verified_1"]

    # Out-of-zone sighting and unverified sighting must be rejected at proposal
    s_unver = SightingEvent(
        sighting_id="s_unver_1",
        site_id="plant-1",
        camera_id="cam-01",
        zone_id="z-stores",
        track_id="t3",
        ts_start=t0,
        ts_end=t0,
        person_id=p1,
        machine_status="HIGH_CANDIDATE",
        match_score=0.88,
        model_version="m",
        settings_version=1,
    )
    s_out_zone = SightingEvent(
        sighting_id="s_out_zone_1",
        site_id="plant-1",
        camera_id="cam-09",
        zone_id="z-canteen",
        track_id="t4",
        ts_start=t0,
        ts_end=t0,
        person_id=p1,
        machine_status="HIGH_CANDIDATE",
        match_score=0.88,
        model_version="m",
        settings_version=1,
    )
    store.save(s_unver)
    store.save(s_out_zone)
    review.review(
        sighting_id="s_out_zone_1",
        reviewer_id=operator,
        reviewer_role="OPERATOR",
        decision="CONFIRM",
    )
    with pytest.raises(ValidationError):
        cases._validate_verdict_evidence(proposed, ["s_unver_1"])
    with pytest.raises(OutOfScopeError):
        cases._validate_verdict_evidence(proposed, ["s_out_zone_1"])

    # If the confirmed sighting is later rejected after proposal, sign-off must fail
    review.review(
        sighting_id="s_verified_1",
        reviewer_id=operator,
        reviewer_role="OPERATOR",
        decision="REJECT",
        note="Re-evaluated before sign-off",
    )
    with pytest.raises(ValidationError):
        cases.signoff_verdict(
            c.case_id,
            approver_id=approver,
            actor_role="APPROVER",
            decision="SIGNOFF",
        )
