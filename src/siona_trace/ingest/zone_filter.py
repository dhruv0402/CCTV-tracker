"""Zone-exclusion enforcement at ingestion (Hard Rule 4)."""

from collections.abc import Iterator

from siona_trace.core.logging import get_logger
from siona_trace.ingest.interfaces import SampledFrame

logger = get_logger(__name__)


def filter_excluded_zones(
    frames: Iterator[SampledFrame],
    excluded_zones: set[str],
) -> Iterator[SampledFrame]:
    """Drop frames from excluded zones at ingestion; nothing is stored."""
    for frame in frames:
        if frame.zone_id in excluded_zones:
            logger.debug(
                "frame_dropped_excluded_zone",
                camera_id=frame.camera_id,
                zone_id=frame.zone_id,
            )
            continue
        yield frame
