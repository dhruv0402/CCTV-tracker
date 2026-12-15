from __future__ import annotations

from collections.abc import Iterator

import pytest

from siona_trace.core.config import get_settings


@pytest.fixture(autouse=True)
def _clear_settings_cache() -> Iterator[None]:
    """Ensure cached Settings do not leak across tests."""
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
