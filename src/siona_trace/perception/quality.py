"""Face quality scoring (blur, size, brightness, aspect ratio)."""

import cv2
import numpy as np
from numpy.typing import NDArray

from siona_trace.perception.interfaces import DetectedFace, FaceQuality, QualityResult


class DefaultFaceQuality(FaceQuality):
    """Assess face crop quality in [0, 1] using Laplacian blur, size, and brightness."""

    def __init__(
        self,
        min_face_px: int = 40,
        blur_threshold: float = 50.0,
        min_brightness: float = 35.0,
        max_brightness: float = 225.0,
    ) -> None:
        self._min_face_px = min_face_px
        self._blur_threshold = blur_threshold
        self._min_brightness = min_brightness
        self._max_brightness = max_brightness

    def assess(
        self, image: NDArray[np.uint8], face: DetectedFace, min_quality: float = 0.4
    ) -> QualityResult:
        h_img, w_img = image.shape[:2]
        x1, y1, x2, y2 = face.bbox
        x1_i = max(0, int(x1))
        y1_i = max(0, int(y1))
        x2_i = min(w_img, int(x2))
        y2_i = min(h_img, int(y2))

        w = x2_i - x1_i
        h = y2_i - y1_i
        reasons: list[str] = []

        if w < self._min_face_px or h < self._min_face_px:
            reasons.append("face_too_small")

        crop = image[y1_i:y2_i, x1_i:x2_i]
        if crop.size == 0:
            return QualityResult(score=0.0, is_usable=False, reasons=["empty_crop"])

        gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY) if crop.ndim == 3 else crop
        blur_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        brightness = float(gray.mean())

        if blur_var < self._blur_threshold:
            reasons.append("too_blurry")
        if brightness < self._min_brightness:
            reasons.append("too_dark")
        elif brightness > self._max_brightness:
            reasons.append("overexposed")

        if len(face.landmarks) == 5:
            left_eye, right_eye, nose = face.landmarks[0], face.landmarks[1], face.landmarks[2]
            eye_dist = abs(right_eye[0] - left_eye[0])
            if eye_dist > 1.0:
                nose_offset = abs(nose[0] - (left_eye[0] + right_eye[0]) / 2.0) / eye_dist
                if nose_offset > 0.45:
                    reasons.append("extreme_pose_yaw")

        size_score = min(1.0, min(w, h) / (self._min_face_px * 2.0))
        blur_score = min(1.0, blur_var / (self._blur_threshold * 3.0))
        bright_score = 1.0 if self._min_brightness <= brightness <= self._max_brightness else 0.2
        score = round(0.4 * size_score + 0.4 * blur_score + 0.2 * bright_score, 4)
        is_usable = score >= min_quality and len(reasons) == 0
        return QualityResult(score=score, is_usable=is_usable, reasons=reasons)
