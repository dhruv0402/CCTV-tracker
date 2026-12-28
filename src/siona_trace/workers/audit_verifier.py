"""Scheduled background verifier for the hash-chained audit log."""

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import dataclass

from siona_trace.core.logging import get_logger
from siona_trace.services.audit import AuditLog

logger = get_logger(__name__)


@dataclass(frozen=True)
class AuditVerifyResult:
    ok: bool
    checked_count: int
    first_broken_id: int | None


class AuditChainVerifier:
    """Periodically verifies audit log hash-chain integrity and invokes an alert callback."""

    def __init__(
        self,
        audit: AuditLog,
        *,
        interval_s: float = 300.0,
        on_tamper: Callable[[AuditVerifyResult], None] | None = None,
    ) -> None:
        self._audit = audit
        self._interval_s = interval_s
        self._on_tamper = on_tamper
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self.last_result: AuditVerifyResult | None = None

    def run_once(self) -> AuditVerifyResult:
        ok, checked, broken_id = self._audit.verify_chain()
        res = AuditVerifyResult(ok=ok, checked_count=checked, first_broken_id=broken_id)
        self.last_result = res
        if ok:
            logger.info("audit_chain_verified", checked_count=checked)
        else:
            logger.error(
                "audit_chain_broken",
                checked_count=checked,
                first_broken_id=broken_id,
            )
            if self._on_tamper is not None:
                self._on_tamper(res)
        return res

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)

    def _loop(self) -> None:
        while not self._stop_event.is_set():
            self.run_once()
            self._stop_event.wait(self._interval_s)
