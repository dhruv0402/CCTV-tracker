"""Classical CV preprocessing helpers for hybrid CCTV face-recognition pipelines."""

from __future__ import annotations

import cv2
import numpy as np
from numpy.typing import NDArray


def normalize_illumination_clahe(
    bgr_crop: NDArray[np.uint8],
    *,
    clip_limit: float = 2.0,
    tile_grid_size: tuple[int, int] = (8, 8),
) -> NDArray[np.uint8]:
    """Apply CLAHE on the LAB luminance channel to stabilize dark/backlit doorway crops."""
    if bgr_crop.ndim != 3 or bgr_crop.shape[2] != 3:
        raise ValueError("Expected a 3-channel BGR uint8 image.")
    lab = cv2.cvtColor(bgr_crop, cv2.COLOR_BGR2LAB)
    l_chan, a_chan, b_chan = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=tile_grid_size)
    l_norm = clahe.apply(l_chan)
    merged = cv2.merge((l_norm, a_chan, b_chan))
    return cv2.cvtColor(merged, cv2.COLOR_LAB2BGR).astype(np.uint8)
