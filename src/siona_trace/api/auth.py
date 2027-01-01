"""Authentication provider interface and local argon2id + TOTP + JWT implementation."""

import os
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Literal
from uuid import UUID, uuid4

import jwt
import pyotp
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from siona_trace.core.errors import ForbiddenError
from siona_trace.core.time import now_utc

Role = Literal[
    "ADMIN",
    "ENROLMENT_OFFICER",
    "OPERATOR",
    "INVESTIGATOR",
    "APPROVER",
    "AUDITOR",
]


@dataclass
class UserRecord:
    user_id: UUID
    username: str
    password_hash: str
    totp_secret: str
    role: Role
    site_scope: list[str]
    active: bool = True
    failed_attempts: int = 0
    locked_until: datetime | None = None


@dataclass(frozen=True)
class AuthenticatedUser:
    user_id: UUID
    username: str
    role: Role
    site_scope: list[str]


class AuthProvider(ABC):
    @abstractmethod
    def authenticate(self, username: str, password: str, totp_code: str) -> str:
        """Verify credentials and return a signed JWT."""

    @abstractmethod
    def verify_token(self, token: str) -> AuthenticatedUser:
        """Verify JWT and return AuthenticatedUser."""


class LocalAuthProvider(AuthProvider):
    """Local dev auth provider using argon2id, TOTP, lockout, and HS256 JWT."""

    def __init__(
        self,
        jwt_secret: str,
        *,
        env: str | None = None,
        max_failures: int = 5,
        token_ttl_minutes: int = 60,
        user_repo: Any | None = None,
    ) -> None:
        self._jwt_secret = jwt_secret
        self._env = env
        self._max_failures = max_failures
        self._token_ttl = timedelta(minutes=token_ttl_minutes)
        self._hasher = PasswordHasher()
        self._users: dict[str, UserRecord] = {}
        self._used_totp: dict[str, set[str]] = {}
        self._user_repo = user_repo

    def register_user(
        self,
        *,
        username: str,
        password: str,
        role: Role,
        site_scope: list[str] | None = None,
        totp_secret: str | None = None,
    ) -> UserRecord:
        secret = totp_secret or pyotp.random_base32()
        rec = UserRecord(
            user_id=uuid4(),
            username=username,
            password_hash=self._hasher.hash(password),
            totp_secret=secret,
            role=role,
            site_scope=list(site_scope)
            if site_scope is not None
            else (["plant-1"] if self._effective_env() == "development" else []),
        )
        self._users[username] = rec
        if self._user_repo is not None:
            self._user_repo.upsert_user(
                user_id=rec.user_id,
                username=rec.username,
                password_hash=rec.password_hash,
                totp_secret=rec.totp_secret,
                role=rec.role,
                site_scope=rec.site_scope,
                active=rec.active,
            )
        return rec

    def _effective_env(self) -> str:
        return self._env if self._env is not None else os.environ.get("ENV", "development")

    def authenticate(self, username: str, password: str, totp_code: str) -> str:
        user = self._users.get(username)
        if user is None and self._user_repo is not None:
            row = self._user_repo.get_by_username(username)
            if row is not None:
                user = UserRecord(
                    user_id=row["user_id"],
                    username=row["username"],
                    password_hash=row["password_hash"],
                    totp_secret=row["totp_secret"],
                    role=row["role"],
                    site_scope=row["site_scope"],
                    active=row["active"],
                )
                self._users[username] = user
        if user is None or not user.active:
            raise ForbiddenError("Invalid credentials", code="AUTH_FAILED")
        now = now_utc()
        if user.locked_until is not None:
            if user.locked_until > now:
                raise ForbiddenError("Account temporarily locked", code="ACCOUNT_LOCKED")
            user.failed_attempts = 0
            user.locked_until = None
        elif user.failed_attempts >= self._max_failures:
            raise ForbiddenError("Account locked", code="ACCOUNT_LOCKED")

        try:
            self._hasher.verify(user.password_hash, password)
        except VerifyMismatchError as exc:
            user.failed_attempts += 1
            if user.failed_attempts >= self._max_failures:
                user.locked_until = now + timedelta(minutes=5)
            raise ForbiddenError("Invalid credentials", code="AUTH_FAILED") from exc

        if self._effective_env() != "development":
            if not pyotp.TOTP(user.totp_secret).verify(totp_code, valid_window=1):
                user.failed_attempts += 1
                raise ForbiddenError("Invalid TOTP code", code="AUTH_FAILED")
            used = self._used_totp.setdefault(username, set())
            if totp_code in used:
                raise ForbiddenError("TOTP code already used", code="AUTH_FAILED")
            used.add(totp_code)

        user.failed_attempts = 0
        user.locked_until = None
        now = now_utc()
        payload = {
            "sub": str(user.user_id),
            "username": user.username,
            "role": user.role,
            "site_scope": user.site_scope,
            "iat": int(now.timestamp()),
            "exp": int((now + self._token_ttl).timestamp()),
        }
        return jwt.encode(payload, self._jwt_secret, algorithm="HS256")

    def verify_token(self, token: str) -> AuthenticatedUser:
        try:
            payload = jwt.decode(
                token,
                self._jwt_secret,
                algorithms=["HS256"],
                options={"require": ["sub", "iat", "exp"]},
            )
        except jwt.PyJWTError as exc:
            raise ForbiddenError("Invalid or expired token", code="INVALID_TOKEN") from exc
        try:
            username = payload["username"]
            user_id = UUID(payload["sub"])
            if not isinstance(username, str):
                raise ValueError("Invalid account")
        except (KeyError, ValueError, TypeError, AttributeError) as exc:
            raise ForbiddenError("Invalid session", code="INVALID_TOKEN") from exc

        if self._user_repo is not None:
            row = self._user_repo.get_by_username(username)
            if row is None or not row["active"] or row["user_id"] != user_id:
                raise ForbiddenError("Invalid session", code="INVALID_TOKEN")
            return AuthenticatedUser(user_id, username, row["role"], list(row["site_scope"]))

        rec = self._users.get(username)
        if rec is None or not rec.active or rec.user_id != user_id:
            raise ForbiddenError("Invalid session", code="INVALID_TOKEN")
        return AuthenticatedUser(user_id, username, rec.role, list(rec.site_scope))


class OidcAuthProvider(AuthProvider):
    """OIDC / Keycloak JWT verification adapter for production deployments."""

    def __init__(self, issuer: str, audience: str, jwks_public_key: str) -> None:
        self._issuer = issuer
        self._audience = audience
        self._public_key = jwks_public_key

    def authenticate(self, username: str, password: str, totp_code: str) -> str:
        raise ForbiddenError("OIDC login is handled by the identity provider", code="OIDC_REDIRECT")

    def verify_token(self, token: str) -> AuthenticatedUser:
        try:
            payload = jwt.decode(
                token,
                self._public_key,
                algorithms=["RS256"],
                audience=self._audience,
                issuer=self._issuer,
            )
        except jwt.PyJWTError as exc:
            raise ForbiddenError("Invalid or expired OIDC token", code="INVALID_TOKEN") from exc
        return AuthenticatedUser(
            user_id=UUID(payload["sub"]),
            username=payload.get("preferred_username", payload["sub"]),
            role=payload["role"],
            site_scope=list(payload.get("site_scope", ["plant-1"])),
        )
