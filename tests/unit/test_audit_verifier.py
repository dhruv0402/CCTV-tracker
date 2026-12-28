from __future__ import annotations

from dataclasses import replace
from uuid import uuid4

from siona_trace.services.audit import AuditService
from siona_trace.workers.audit_verifier import AuditChainVerifier, AuditVerifyResult


def test_audit_verifier_intact_and_tampered() -> None:
    audit = AuditService()
    audit.record(actor_id=uuid4(), actor_role="OPERATOR", action="login.success")
    audit.record(actor_id=uuid4(), actor_role="OPERATOR", action="review.thumbnail_revealed")

    alerts: list[AuditVerifyResult] = []
    verifier = AuditChainVerifier(audit, on_tamper=alerts.append)

    res_ok = verifier.run_once()
    assert res_ok.ok is True
    assert res_ok.checked_count == 2
    assert res_ok.first_broken_id is None
    assert alerts == []

    # Simulate tampering with the second audit row
    audit._rows[1] = replace(audit._rows[1], action="tampered.action")
    res_bad = verifier.run_once()
    assert res_bad.ok is False
    assert res_bad.first_broken_id == audit._rows[1].id
    assert len(alerts) == 1
