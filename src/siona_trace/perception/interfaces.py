"""Perception interfaces so every AI component can be swapped."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

import numpy as np
from numpy.typing import NDArray


@dataclass(frozen=True)
class DetectedFace:
    """Bounding box and confidence for a detected face."""

    bbox: tuple[float, float, float, float]  # x1, y1, x2, y2
    confidence: float
    landmarks: tuple[tuple[float, float], ...] = ()


@dataclass(frozen=True)
class QualityResult:
    """Face quality assessment result."""

    score: float
    is_usable: bool
    reasons: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class TrackState:
    """Active per-camera track."""

    track_id: str
    bbox: tuple[float, float, float, float]
    confidence: float
    age: int = 1


class FaceDetector(ABC):
    @abstractmethod
    def detect(self, image: NDArray[np.uint8]) -> list[DetectedFace]:
        """Detect faces in a BGR image."""


class FaceQuality(ABC):
    @abstractmethod
    def assess(
        self, image: NDArray[np.uint8], face: DetectedFace, min_quality: float = 0.4
    ) -> QualityResult:
        """Score face quality in [0, 1] and check against min_quality."""


class FaceEmbedder(ABC):
    @abstractmethod
    def embed(self, face_crop: NDArray[np.uint8]) -> NDArray[np.float32]:
        """Return L2-normalised 512-d embedding."""


class Tracker(ABC):
    @abstractmethod
    def update(self, detections: list[DetectedFace]) -> list[TrackState]:
        """Update tracker with current frame detections and return active tracks."""

    @abstractmethod
    def pop_closed_tracks(self) -> list[str]:
        """Return track_ids that have closed since the last call."""


class BodyEmbedder(ABC):
    @abstractmethod
    def embed(self, body_crop: NDArray[np.uint8]) -> NDArray[np.float32]:
        """Return L2-normalised body re-ID embedding."""


class LivenessChecker(ABC):
    @abstractmethod
    def check(self, face_crop: NDArray[np.uint8]) -> tuple[bool, float]:
        """Return (is_live, score) for passive liveness."""
