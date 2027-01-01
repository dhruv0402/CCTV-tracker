"""Offline fixed-camera baseline: surface package-shaped motion, never an identity."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from time import perf_counter

import cv2
import numpy as np


@dataclass(frozen=True)
class CandidateWindow:
    start_s: float
    end_s: float


@dataclass(frozen=True)
class SearchResult:
    windows: tuple[CandidateWindow, ...]
    decoded_frames: int
    sampled_frames: int
    source_seconds: float
    elapsed_seconds: float
    suppressed_samples: int


def scan_video(
    path: Path, *, roi: tuple[float, float, float, float] = (0.0, 0.0, 1.0, 1.0)
) -> SearchResult:
    """Analyze a trusted local, constant-frame-rate clip. No network or frame retention."""
    x0, y0, x1, y1 = roi
    if not (0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1):
        raise ValueError("Invalid normalized region of interest")
    if path.suffix.lower() not in {".avi", ".mp4", ".mov", ".mkv"} or not path.is_file():
        raise ValueError("A supported local video file is required")
    if path.stat().st_size > 500_000_000:
        raise ValueError("Local video exceeds the 500 MB limit")

    started = perf_counter()
    capture = cv2.VideoCapture(str(path.resolve()))
    try:
        if not capture.isOpened():
            raise ValueError("Could not open local video")
        fps = capture.get(cv2.CAP_PROP_FPS)
        frame_count = capture.get(cv2.CAP_PROP_FRAME_COUNT)
        width = capture.get(cv2.CAP_PROP_FRAME_WIDTH)
        height = capture.get(cv2.CAP_PROP_FRAME_HEIGHT)
        if not (
            5 <= fps <= 60
            and 1 <= frame_count <= fps * 600
            and 32 <= width <= 3840
            and 32 <= height <= 2160
        ):
            raise ValueError("Unsupported or incomplete video metadata")
        if frame_count / fps < 2:
            raise ValueError("Video is too short for background warm-up")

        stride = max(1, round(fps / 8))
        step_s = stride / fps
        background = cv2.createBackgroundSubtractorMOG2(
            history=64, varThreshold=16, detectShadows=False
        )
        warmup_end = 1.0
        kernel = np.ones((3, 3), dtype=np.uint8)
        windows: list[CandidateWindow] = []
        first: float | None = None
        last = 0.0
        hits = decoded = sampled = suppressed = 0

        def close_window() -> None:
            nonlocal first, hits
            if first is not None and hits >= 3:
                windows.append(CandidateWindow(round(first, 3), round(last + step_s, 3)))
            first, hits = None, 0

        while decoded < int(frame_count):
            ok, frame = capture.read()
            if not ok or frame is None:
                raise ValueError("Video ended before the declared frame count")
            idx = decoded
            decoded += 1
            if idx % stride:
                continue
            sampled += 1
            ts = idx / fps
            h, w = frame.shape[:2]
            if not (32 <= w <= 3840 and 32 <= h <= 2160):
                raise ValueError("Unsupported decoded video dimensions")
            patch = frame[int(y0 * h) : int(y1 * h), int(x0 * w) : int(x1 * w)]
            if min(patch.shape[:2]) < 16:
                raise ValueError("Region of interest is too small")
            if patch.shape[1] > 480:
                patch = cv2.resize(
                    patch,
                    (480, max(16, round(480 * patch.shape[0] / patch.shape[1]))),
                    interpolation=cv2.INTER_AREA,
                )
            gray = cv2.cvtColor(patch, cv2.COLOR_BGR2GRAY)
            if ts < warmup_end:
                background.apply(gray)
                continue

            foreground = background.apply(gray, learningRate=0)
            if cv2.countNonZero(foreground) > 0.40 * foreground.size:
                close_window()
                suppressed += 1
                background = cv2.createBackgroundSubtractorMOG2(
                    history=64, varThreshold=16, detectShadows=False
                )
                background.apply(gray)
                warmup_end = ts + 1.0
                continue

            foreground = cv2.morphologyEx(foreground, cv2.MORPH_OPEN, kernel)
            contours, _ = cv2.findContours(foreground, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            candidate = False
            for contour in contours:
                area = cv2.contourArea(contour)
                if area < max(45.0, 0.002 * foreground.size):
                    continue
                _center, dimensions, _angle = cv2.minAreaRect(contour)
                short, long = sorted(dimensions)
                if short <= 0 or not (1.12 <= long / short <= 3.6):
                    continue
                if area / (short * long) < 0.72:
                    continue
                corners = cv2.approxPolyDP(contour, 0.03 * cv2.arcLength(contour, True), True)
                if len(corners) == 4 and cv2.isContourConvex(corners):
                    candidate = True
                    break
            if first is not None and ts - last > max(0.4, 2 * step_s):
                close_window()
            if candidate:
                if first is None:
                    first = ts
                last = ts
                hits += 1

        close_window()
        duration = decoded / fps
        return SearchResult(
            windows=tuple(
                CandidateWindow(window.start_s, min(window.end_s, duration)) for window in windows
            ),
            decoded_frames=decoded,
            sampled_frames=sampled,
            source_seconds=duration,
            elapsed_seconds=perf_counter() - started,
            suppressed_samples=suppressed,
        )
    finally:
        capture.release()
