"""Ingest interfaces for video frame sources."""

from abc import ABC, abstractmethod
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime

import numpy as np
from numpy.typing import NDArray


@dataclass(frozen=True)
class SampledFrame:
    """A single sampled video frame."""

    frame_id: str
    camera_id: str
    site_id: str
    zone_id: str
    ts: datetime
    image: NDArray[np.uint8]


class FrameSource(ABC):
    """Interface for camera/video frame sources."""

    @abstractmethod
    def open(self) -> None:
        """Open the underlying stream or file."""

    @abstractmethod
    def read_frames(self, sample_fps: float = 5.0) -> Iterator[SampledFrame]:
        """Yield sampled frames at up to sample_fps."""

    @abstractmethod
    def close(self) -> None:
        """Release resources."""

    @property
    @abstractmethod
    def status(self) -> str:
        """Return health status (OK, DEGRADED, CLOCK_SUSPECT, CLOSED)."""
