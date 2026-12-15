"""Structured JSON logging with PII and biometric data scrubber."""

import logging
import sys
from collections.abc import MutableMapping
from typing import Any

import structlog

# Substrings that must never appear in logs (personal data, embeddings, image bytes, secrets)
REDACTED_SUBSTRINGS = (
    "name",
    "employee_code",
    "username",
    "embedding",
    "image",
    "frame_bytes",
    "crop_bytes",
    "password",
    "totp",
    "secret",
    "authorization",
    "cookie",
    "rtsp_url",
    "source_ref",
    "reason",
    "note",
    "reasoning",
    "jwt",
    "token",
)


def _scrub_value(val: Any) -> Any:
    if isinstance(val, (bytes, bytearray)):
        return "[REDACTED_BYTES]"
    if isinstance(val, dict):
        return {
            k: "[REDACTED]"
            if any(sub in str(k).lower() for sub in REDACTED_SUBSTRINGS)
            else _scrub_value(v)
            for k, v in val.items()
        }
    if isinstance(val, list):
        return [_scrub_value(item) for item in val]
    return val


def scrub_pii(
    _logger: Any, _method_name: str, event_dict: MutableMapping[str, Any]
) -> MutableMapping[str, Any]:
    """Recursively redact sensitive keys and raw bytes from log events."""
    for key in list(event_dict.keys()):
        if any(sub in str(key).lower() for sub in REDACTED_SUBSTRINGS):
            event_dict[key] = "[REDACTED]"
        else:
            event_dict[key] = _scrub_value(event_dict[key])
    return event_dict


def configure_logging(level: str = "INFO") -> None:
    """Configure structlog for JSON output with PII scrubbing."""
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, level.upper(), logging.INFO),
    )
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            scrub_pii,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, level.upper(), logging.INFO)
        ),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """Return a bound structlog logger."""
    return structlog.get_logger(name)  # type: ignore[no-any-return]
