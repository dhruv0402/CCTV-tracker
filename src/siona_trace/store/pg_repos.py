"""PostgreSQL persistence repositories for users, persons/consents, cases, and reviews."""

from __future__ import annotations

import os
from datetime import datetime
from typing import Any
from uuid import UUID

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from sqlalchemy import create_engine, text


class PostgresUserRepo:
    """Persist and load users from the `users` table."""

    def __init__(self, database_sync_url: str, *, key_bytes: bytes | None = None) -> None:
        self._engine = create_engine(database_sync_url, pool_pre_ping=True)
        self._key = key_bytes if key_bytes is not None and len(key_bytes) == 32 else None

    def _encrypt(self, plaintext: str) -> bytes:
        raw = plaintext.encode("utf-8")
        if self._key is None:
            return raw
        nonce = os.urandom(12)
        return nonce + AESGCM(self._key).encrypt(nonce, raw, None)

    def _decrypt(self, blob: bytes) -> str:
        if self._key is None or len(blob) <= 12:
            return blob.decode("utf-8")
        return AESGCM(self._key).decrypt(blob[:12], blob[12:], None).decode("utf-8")

    def upsert_user(
        self,
        *,
        user_id: UUID,
        username: str,
        password_hash: str,
        totp_secret: str,
        role: str,
        site_scope: list[str],
        active: bool = True,
    ) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                text(
                    """
                    INSERT INTO users (
                        user_id, username, password_hash, totp_secret_enc, role, site_scope, active
                    ) VALUES (
                        :user_id, :username, :password_hash, :totp_secret_enc,
                        :role, :site_scope, :active
                    )
                    ON CONFLICT (username) DO UPDATE SET
                        password_hash = EXCLUDED.password_hash,
                        totp_secret_enc = EXCLUDED.totp_secret_enc,
                        role = EXCLUDED.role,
                        site_scope = EXCLUDED.site_scope,
                        active = EXCLUDED.active
                    """
                ),
                {
                    "user_id": user_id,
                    "username": username,
                    "password_hash": password_hash,
                    "totp_secret_enc": self._encrypt(totp_secret),
                    "role": role,
                    "site_scope": site_scope,
                    "active": active,
                },
            )

    def get_by_username(self, username: str) -> dict[str, Any] | None:
        with self._engine.connect() as conn:
            row = (
                conn.execute(
                    text(
                        "SELECT user_id, username, password_hash, totp_secret_enc, "
                        "role, site_scope, active FROM users WHERE username = :u"
                    ),
                    {"u": username},
                )
                .mappings()
                .first()
            )
        if row is None:
            return None
        secret_raw = row["totp_secret_enc"]
        totp_secret = self._decrypt(bytes(secret_raw)) if secret_raw is not None else ""
        return {
            "user_id": row["user_id"],
            "username": row["username"],
            "password_hash": row["password_hash"],
            "totp_secret": totp_secret,
            "role": row["role"],
            "site_scope": list(row["site_scope"] or []),
            "active": bool(row["active"]),
        }


class PostgresPersonRepo:
    """Persist and load persons and consents."""

    def __init__(self, database_sync_url: str, *, key_bytes: bytes | None = None) -> None:
        self._engine = create_engine(database_sync_url, pool_pre_ping=True)
        self._key = key_bytes if key_bytes is not None and len(key_bytes) == 32 else None

    def _encrypt(self, plaintext: str) -> bytes:
        raw = plaintext.encode("utf-8")
        if self._key is None:
            return raw
        nonce = os.urandom(12)
        return nonce + AESGCM(self._key).encrypt(nonce, raw, None)

    def _decrypt(self, blob: bytes) -> str:
        if self._key is None or len(blob) <= 12:
            return blob.decode("utf-8")
        return AESGCM(self._key).decrypt(blob[:12], blob[12:], None).decode("utf-8")

    def upsert_person(
        self,
        *,
        person_id: UUID,
        employee_code: str | None,
        full_name: str,
        person_type: str,
        status: str,
        expires_at: datetime | None,
    ) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                text(
                    """
                    INSERT INTO persons (
                        person_id, employee_code, full_name, person_type, status, expires_at
                    ) VALUES (
                        :person_id, :employee_code, :full_name, :person_type, :status, :expires_at
                    )
                    ON CONFLICT (person_id) DO UPDATE SET
                        status = EXCLUDED.status,
                        expires_at = EXCLUDED.expires_at
                    """
                ),
                {
                    "person_id": person_id,
                    "employee_code": employee_code,
                    "full_name": full_name,
                    "person_type": person_type,
                    "status": status,
                    "expires_at": expires_at,
                },
            )

    def insert_consent(
        self,
        *,
        consent_id: UUID,
        person_id: UUID,
        notice_version: str,
        language: str,
        given_at: datetime,
        recorded_by: UUID,
    ) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                text(
                    """
                    INSERT INTO consents (
                        consent_id, person_id, notice_version, language, given_at, recorded_by
                    ) VALUES (
                        :consent_id, :person_id, :notice_version, :language, :given_at, :recorded_by
                    )
                    """
                ),
                {
                    "consent_id": consent_id,
                    "person_id": person_id,
                    "notice_version": notice_version,
                    "language": language,
                    "given_at": given_at,
                    "recorded_by": recorded_by,
                },
            )


class PostgresCaseRepo:
    """Persist cases, approvals, and verdicts."""

    def __init__(self, database_sync_url: str, *, key_bytes: bytes | None = None) -> None:
        self._engine = create_engine(database_sync_url, pool_pre_ping=True)
        self._key = key_bytes if key_bytes is not None and len(key_bytes) == 32 else None

    def _encrypt(self, plaintext: str) -> bytes:
        raw = plaintext.encode("utf-8")
        if self._key is None:
            return raw
        nonce = os.urandom(12)
        return nonce + AESGCM(self._key).encrypt(nonce, raw, None)

    def _decrypt(self, blob: bytes) -> str:
        if self._key is None or len(blob) <= 12:
            return blob.decode("utf-8")
        return AESGCM(self._key).decrypt(blob[:12], blob[12:], None).decode("utf-8")

    def upsert_case(
        self,
        *,
        case_id: UUID,
        site_id: str,
        opened_by: UUID,
        reason: str,
        window_start: datetime,
        window_end: datetime,
        scope_person_ids: list[UUID],
        scope_zone_ids: list[str],
        status: str,
        expires_at: datetime | None,
    ) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                text(
                    """
                    INSERT INTO cases (
                        case_id, site_id, opened_by, reason, window_start, window_end,
                        scope_person_ids, scope_zone_ids, status, expires_at
                    ) VALUES (
                        :case_id, :site_id, :opened_by, :reason, :window_start, :window_end,
                        :scope_person_ids, :scope_zone_ids, :status, :expires_at
                    )
                    ON CONFLICT (case_id) DO UPDATE SET
                        status = EXCLUDED.status,
                        expires_at = EXCLUDED.expires_at
                    """
                ),
                {
                    "case_id": case_id,
                    "site_id": site_id,
                    "opened_by": opened_by,
                    "reason": reason,
                    "window_start": window_start,
                    "window_end": window_end,
                    "scope_person_ids": scope_person_ids,
                    "scope_zone_ids": scope_zone_ids,
                    "status": status,
                    "expires_at": expires_at,
                },
            )

    def insert_approval(
        self,
        *,
        case_id: UUID,
        approver_id: UUID,
        kind: str,
        decision: str,
        comment: str | None = None,
    ) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                text(
                    """
                    INSERT INTO case_approvals (case_id, approver_id, kind, decision, comment)
                    VALUES (:case_id, :approver_id, :kind, :decision, :comment)
                    """
                ),
                {
                    "case_id": case_id,
                    "approver_id": approver_id,
                    "kind": kind,
                    "decision": decision,
                    "comment": comment,
                },
            )

    def list_cases(self) -> list[dict[str, Any]]:
        with self._engine.connect() as conn:
            rows = (
                conn.execute(
                    text(
                        "SELECT case_id, site_id, opened_by, reason, window_start, window_end, "
                        "scope_person_ids, scope_zone_ids, status, expires_at "
                        "FROM cases ORDER BY created_at DESC"
                    )
                )
                .mappings()
                .all()
            )
        return [dict(r) for r in rows]


class PostgresReviewRepo:
    """Persist sighting review decisions to `sighting_reviews`."""

    def __init__(self, database_sync_url: str, *, key_bytes: bytes | None = None) -> None:
        self._engine = create_engine(database_sync_url, pool_pre_ping=True)
        self._key = key_bytes if key_bytes is not None and len(key_bytes) == 32 else None

    def _encrypt(self, plaintext: str) -> bytes:
        raw = plaintext.encode("utf-8")
        if self._key is None:
            return raw
        nonce = os.urandom(12)
        return nonce + AESGCM(self._key).encrypt(nonce, raw, None)

    def _decrypt(self, blob: bytes) -> str:
        if self._key is None or len(blob) <= 12:
            return blob.decode("utf-8")
        return AESGCM(self._key).decrypt(blob[:12], blob[12:], None).decode("utf-8")

    def insert_review(
        self,
        *,
        review_id: UUID,
        sighting_id: str,
        reviewer_id: UUID,
        decision: str,
        new_person_id: UUID | None,
        note: str | None,
        previous_state: str,
    ) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                text(
                    """
                    INSERT INTO sighting_reviews (
                        review_id, sighting_id, reviewer_id, decision,
                        new_person_id, note, previous_state
                    ) VALUES (
                        :review_id, :sighting_id, :reviewer_id, :decision,
                        :new_person_id, :note, :previous_state
                    )
                    """
                ),
                {
                    "review_id": review_id,
                    "sighting_id": sighting_id,
                    "reviewer_id": reviewer_id,
                    "decision": decision,
                    "new_person_id": new_person_id,
                    "note": note,
                    "previous_state": previous_state,
                },
            )
