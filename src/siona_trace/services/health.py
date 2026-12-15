"""Camera health, readiness score, and clock-skew detection."""

from dataclasses import dataclass


@dataclass
class CameraHealth:
    camera_id: str
    fps: float
    lag_s: float
    drops: int
    clock_skew_s: float
    total_tracklets: int
    usable_tracklets: int

    @property
    def readiness_score(self) -> float:
        if self.total_tracklets == 0:
            return 0.0
        return round(self.usable_tracklets / self.total_tracklets, 4)

    @property
    def status(self) -> str:
        if abs(self.clock_skew_s) > 5.0:
            return "CLOCK_SUSPECT"
        if self.lag_s > 5.0 or self.fps < 1.0:
            return "DEGRADED"
        return "OK"
