"""File and RTSP FrameSource implementations."""

import time
from collections import deque
from collections.abc import Iterator
from datetime import timedelta

import cv2
import numpy as np

from siona_trace.core.ids import new_id
from siona_trace.core.logging import get_logger
from siona_trace.core.time import now_utc
from siona_trace.ingest.interfaces import FrameSource, SampledFrame

logger = get_logger(__name__)


class FileFrameSource(FrameSource):
    """Read frames from a local video file (dev/simulation mode)."""

    def __init__(
        self,
        path: str,
        camera_id: str,
        site_id: str,
        zone_id: str,
    ) -> None:
        self._path = path
        self._camera_id = camera_id
        self._site_id = site_id
        self._zone_id = zone_id
        self._cap: cv2.VideoCapture | None = None
        self._status = "CLOSED"

    def open(self) -> None:
        self._cap = cv2.VideoCapture(self._path)
        if not self._cap.isOpened():
            self._status = "DEGRADED"
            raise RuntimeError(f"Failed to open video file: {self._path}")
        self._status = "OK"

    def read_frames(self, sample_fps: float = 5.0) -> Iterator[SampledFrame]:
        if self._cap is None or not self._cap.isOpened():
            self.open()
        assert self._cap is not None

        native_fps = self._cap.get(cv2.CAP_PROP_FPS) or 25.0
        step = max(1, int(round(native_fps / sample_fps)))
        idx = 0
        base_ts = now_utc()

        while True:
            ok, frame = self._cap.read()
            if not ok:
                break
            if idx % step == 0:
                ts = base_ts + timedelta(seconds=idx / native_fps)
                yield SampledFrame(
                    frame_id=new_id("frm"),
                    camera_id=self._camera_id,
                    site_id=self._site_id,
                    zone_id=self._zone_id,
                    ts=ts,
                    image=frame.astype(np.uint8),
                )
            idx += 1

    def close(self) -> None:
        if self._cap is not None:
            self._cap.release()
            self._cap = None
        self._status = "CLOSED"

    @property
    def status(self) -> str:
        return self._status


class RtspFrameSource(FrameSource):
    """RTSP stream source with exponential backoff (1s-60s) and drop-oldest backpressure."""

    def __init__(
        self,
        rtsp_url: str,
        camera_id: str,
        site_id: str,
        zone_id: str,
        *,
        max_queue_size: int = 30,
        max_clock_skew_s: float = 5.0,
    ) -> None:
        self._url = rtsp_url
        self._camera_id = camera_id
        self._site_id = site_id
        self._zone_id = zone_id
        self._max_queue_size = max_queue_size
        self._max_clock_skew_s = max_clock_skew_s
        self._cap: cv2.VideoCapture | None = None
        self._status = "CLOSED"
        self._buffer: deque[SampledFrame] = deque(maxlen=max_queue_size)
        self.frames_dropped_total = 0

    def open(self) -> None:
        backoff = 1.0
        while True:
            cap = cv2.VideoCapture(self._url)
            if cap.isOpened():
                self._cap = cap
                self._status = "OK"
                return
            self._status = "DEGRADED"
            logger.warning("rtsp_reconnect", camera_id=self._camera_id, backoff_s=backoff)
            time.sleep(backoff)
            backoff = min(60.0, backoff * 2.0)

    def read_frames(self, sample_fps: float = 5.0) -> Iterator[SampledFrame]:
        if self._cap is None or not self._cap.isOpened():
            self.open()
        assert self._cap is not None

        interval = 1.0 / max(0.1, sample_fps)
        last_sample = 0.0

        while True:
            ok, frame = self._cap.read()
            if not ok:
                self._status = "DEGRADED"
                self.close()
                self.open()
                continue

            now_mono = time.monotonic()
            if now_mono - last_sample < interval:
                continue
            last_sample = now_mono

            if len(self._buffer) == self._max_queue_size:
                self.frames_dropped_total += 1
            sampled = SampledFrame(
                frame_id=new_id("frm"),
                camera_id=self._camera_id,
                site_id=self._site_id,
                zone_id=self._zone_id,
                ts=now_utc(),
                image=frame.astype(np.uint8),
            )
            self._buffer.append(sampled)
            yield self._buffer.popleft()

    def close(self) -> None:
        if self._cap is not None:
            self._cap.release()
            self._cap = None
        self._status = "CLOSED"

    @property
    def status(self) -> str:
        return self._status
