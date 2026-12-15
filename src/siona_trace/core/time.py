"""UTC and IST (Asia/Kolkata) time helpers."""

from datetime import UTC, datetime
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")


def now_utc() -> datetime:
    """Return current timezone-aware UTC datetime."""
    return datetime.now(UTC)


def now_ist() -> datetime:
    """Return current timezone-aware IST datetime."""
    return datetime.now(IST)


def to_utc(dt: datetime) -> datetime:
    """Convert an aware datetime to UTC."""
    if dt.tzinfo is None:
        raise ValueError("Naive datetime is not allowed; timezone-aware datetime required.")
    return dt.astimezone(UTC)


def to_ist(dt: datetime) -> datetime:
    """Convert an aware datetime to IST (Asia/Kolkata)."""
    if dt.tzinfo is None:
        raise ValueError("Naive datetime is not allowed; timezone-aware datetime required.")
    return dt.astimezone(IST)
