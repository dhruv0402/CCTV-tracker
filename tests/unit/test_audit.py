"""Unit tests for hash-chained AuditService and tamper detection."""

from uuid import uuid4

from siona_trace.services.audit import AuditService


def test_audit_chain_valid_and_tamper_detected() -> None:
    audit = AuditService()
    uid = uuid4()
    audit.record(actor_id=uid, actor_role="OPERATOR", action="sighting.reviewed", target_id="s_1")
    audit.record(actor_id=uid, actor_role="INVESTIGATOR", action="case.created", target_id="c_1")

    ok, checked, broken = audit.verify_chain()
    assert ok is True
    assert checked == 2
    assert broken is None

    # Tamper with row 1
    audit._rows[0].action = "tampered.action"
    ok2, _checked2, broken2 = audit.verify_chain()
    assert ok2 is False
    assert broken2 == 1


def test_audit_chain_50_parallel_writes() -> None:
    from concurrent.futures import ThreadPoolExecutor

    audit = AuditService()
    uid = uuid4()
    with ThreadPoolExecutor(max_workers=10) as pool:
        futures = [
            pool.submit(
                audit.record,
                actor_id=uid,
                actor_role="OPERATOR",
                action=f"concurrent.{i}",
            )
            for i in range(50)
        ]
        for f in futures:
            f.result()

    ok, checked, broken = audit.verify_chain()
    assert ok is True
    assert checked == 50
    assert broken is None
