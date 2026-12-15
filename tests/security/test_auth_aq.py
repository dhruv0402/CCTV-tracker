from __future__ import annotations

from datetime import timedelta

import pyotp
import pytest

from siona_trace.api.auth import LocalAuthProvider
from siona_trace.core.errors import ForbiddenError
from siona_trace.core.time import now_utc


def test_env_param_enforces_totp_without_os_environ() -> None:
    auth = LocalAuthProvider("a" * 32, env="production")
    sec = pyotp.random_base32()
    auth.register_user(username="u1", password="pw-long-enough", role="OPERATOR", totp_secret=sec)
    with pytest.raises(ForbiddenError):
        auth.authenticate("u1", "pw-long-enough", "")
    code = pyotp.TOTP(sec).now()
    tok = auth.authenticate("u1", "pw-long-enough", code)
    assert auth.verify_token(tok).username == "u1"


def test_deactivated_user_token_rejected() -> None:
    auth = LocalAuthProvider("a" * 32, env="development")
    rec = auth.register_user(username="u2", password="pw-long-enough", role="OPERATOR")
    tok = auth.authenticate("u2", "pw-long-enough", "")
    rec.active = False
    with pytest.raises(ForbiddenError):
        auth.verify_token(tok)


def test_lockout_expires_after_cooldown() -> None:
    auth = LocalAuthProvider("a" * 32, env="development", max_failures=2)
    rec = auth.register_user(username="u3", password="pw-long-enough", role="OPERATOR")
    for _ in range(2):
        with pytest.raises(ForbiddenError):
            auth.authenticate("u3", "wrong-password", "")
    with pytest.raises(ForbiddenError):
        auth.authenticate("u3", "pw-long-enough", "")
    # Simulate cooldown elapsed
    rec.locked_until = now_utc() - timedelta(seconds=1)
    tok = auth.authenticate("u3", "pw-long-enough", "")
    assert auth.verify_token(tok).username == "u3"
