"""RTSP Watchdog with bounded ring buffer, exponential backoff, and stall detection."""

from __future__ import annotations

import contextlib
import threading
import time
from collections import deque
from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")


class RtspWatchdog[T]:
    """Supervises a frame reader on a background thread with bounded buffer and backoff."""

    def __init__(
        self,
        read_fn: Callable[[], T | None],
        *,
        reconnect_fn: Callable[[], None] | None = None,
        max_buffer: int = 2,
        stall_timeout_s: float = 10.0,
        base_backoff_s: float = 0.5,
        max_backoff_s: float = 30.0,
    ) -> None:
        self._read_fn = read_fn
        self._reconnect_fn = reconnect_fn
        self._buffer: deque[T] = deque(maxlen=max(1, max_buffer))
        self._stall_timeout_s = stall_timeout_s
        self._base_backoff_s = base_backoff_s
        self._max_backoff_s = max_backoff_s
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._last_frame_mono: float = time.monotonic()
        self.frames_dropped: int = 0
        self.reconnect_count: int = 0

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._last_frame_mono = time.monotonic()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)

    def _push(self, frame: T) -> None:
        with self._lock:
            if len(self._buffer) == self._buffer.maxlen:
                self.frames_dropped += 1
            self._buffer.append(frame)
            self._last_frame_mono = time.monotonic()

    def pop_latest(self) -> T | None:
        with self._lock:
            if not self._buffer:
                return None
            return self._buffer.pop()

    @property
    def is_stalled(self) -> bool:
        return (time.monotonic() - self._last_frame_mono) > self._stall_timeout_s

    def _run(self) -> None:
        backoff = self._base_backoff_s
        while not self._stop_event.is_set():
            try:
                frame = self._read_fn()
                if frame is None:
                    raise RuntimeError("Empty frame from source")
                self._push(frame)
                backoff = self._base_backoff_s
            except Exception:
                self.reconnect_count += 1
                if self._reconnect_fn is not None:
                    with contextlib.suppress(Exception):
                        self._reconnect_fn()
                self._stop_event.wait(backoff)
                backoff = min(self._max_backoff_s, backoff * 2.0)
