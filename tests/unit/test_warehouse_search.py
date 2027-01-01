from pathlib import Path

import cv2
import numpy as np
import pytest

from siona_trace.perception.warehouse_search import scan_video

FPS = 12


def write_fixture(path: Path, *, foreground: str, frames: int = 60) -> None:
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"MJPG"), FPS, (320, 180))
    assert writer.isOpened()
    try:
        for index in range(frames):
            frame = np.full((180, 320, 3), 42, dtype=np.uint8)
            if 18 <= index < 42:
                x = 25 + (index - 18) * 5
                if foreground == "box":
                    cv2.rectangle(frame, (x, 95), (x + 54, 131), (130, 155, 175), -1)
                elif foreground == "rotated":
                    corners = cv2.boxPoints(((x + 27.0, 112.0), (54.0, 36.0), 42.0))
                    cv2.fillConvexPoly(frame, corners.astype(np.int32), (130, 155, 175))
                elif foreground == "round":
                    cv2.circle(frame, (x + 25, 112), 20, (130, 155, 175), -1)
            if foreground == "lighting" and index >= 18:
                frame[:] = 126
            writer.write(frame)
    finally:
        writer.release()


@pytest.mark.parametrize("foreground", ["box", "rotated"])
def test_candidate_interval_points_to_the_box_in_a_local_video(
    tmp_path: Path, foreground: str
) -> None:
    path = tmp_path / "box.avi"
    write_fixture(path, foreground=foreground)
    result = scan_video(path)
    assert result.decoded_frames == 60
    assert len(result.windows) == 1
    window = result.windows[0]
    assert 1.25 <= window.start_s <= 2.1
    assert 2.75 <= window.end_s <= 3.85


@pytest.mark.parametrize("foreground", ["empty", "round", "lighting"])
def test_ordinary_negative_scenes_do_not_create_candidates(tmp_path: Path, foreground: str) -> None:
    path = tmp_path / "negative.avi"
    write_fixture(path, foreground=foreground)
    assert not scan_video(path).windows


def test_missing_or_invalid_video_fails_without_returning_an_empty_success(tmp_path: Path) -> None:
    path = tmp_path / "broken.avi"
    path.write_bytes(b"not a video")
    with pytest.raises(ValueError, match="video"):
        scan_video(path)


def test_short_video_does_not_claim_search_coverage(tmp_path: Path) -> None:
    path = tmp_path / "short.avi"
    write_fixture(path, foreground="empty", frames=5)
    with pytest.raises(ValueError, match="short"):
        scan_video(path)


def test_truncated_recording_does_not_return_a_partial_success(tmp_path: Path) -> None:
    path = tmp_path / "truncated.avi"
    write_fixture(path, foreground="box")
    data = path.read_bytes()
    path.write_bytes(data[: len(data) * 2 // 3])
    with pytest.raises(ValueError, match="frame count|video"):
        scan_video(path)
