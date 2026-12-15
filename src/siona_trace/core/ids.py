"""ULID-based opaque identifier generation."""

from ulid import ULID


def new_id(prefix: str = "") -> str:
    """Generate a lexicographically sortable ULID string, optionally prefixed."""
    uid = str(ULID())
    return f"{prefix}_{uid}" if prefix else uid
