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
    """Compute SHA256(prev_hash || canonical_json(row_without_hash)) with UTC epoch us."""
    ts_us = int(row.ts.timestamp() * 1_000_000)
    payload = {
        "id": row.id,
        "ts_us": ts_us,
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


class AuditLog:
    """Common interface for in-memory and PostgreSQL audit logs."""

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
    ) -> int:
        raise NotImplementedError

    def query(
        self,
        *,
        actor_id: UUID | None = None,
        case_id: UUID | None = None,
        action: str | None = None,
    ) -> list[AuditRow]:
        raise NotImplementedError

    def verify_chain(self) -> tuple[bool, int, int | None]:
        raise NotImplementedError


class AuditService(AuditLog):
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
    ) -> int:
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
            return row.id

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


class PostgresAuditService(AuditLog):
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
        ip: str | None = None,
        break_glass: bool = False,
    ) -> int:
        from sqlalchemy import text

        with self._engine.begin() as conn:
            conn.execute(text("SELECT pg_advisory_xact_lock(hashtext('siona_audit_log'))"))
            last = conn.execute(text("SELECT hash FROM audit_log ORDER BY id DESC LIMIT 1")).first()
            prev_hash = bytes(last[0]) if last is not None else b"\x00" * 32
            next_id = int(conn.execute(text("SELECT nextval('audit_log_id_seq')")).scalar_one())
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

    def query(
        self,
        *,
        actor_id: UUID | None = None,
        case_id: UUID | None = None,
        action: str | None = None,
    ) -> list[AuditRow]:
        from sqlalchemy import text

        clauses: list[str] = []
        params: dict[str, object] = {}
        if actor_id is not None:
            clauses.append("actor_id = :aid")
            params["aid"] = str(actor_id)
        if case_id is not None:
            clauses.append("case_id = :cid")
            params["cid"] = str(case_id)
        if action is not None:
            clauses.append("action = :act")
            params["act"] = action
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = (
            "SELECT id, ts, actor_id, actor_role, action, target_type, "
            "target_id, case_id, detail, ip, break_glass, prev_hash, hash "
            f"FROM audit_log {where} ORDER BY id DESC LIMIT 200"
        )
        with self._engine.connect() as conn:
            rows = conn.execute(text(sql), params).fetchall()
        return [
            AuditRow(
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
            for r in rows
        ]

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
