"""ONNX Runtime adapters (CPU default, CUDA/TensorRT switchable) + deterministic mock adapters."""

from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort
from numpy.typing import NDArray

from siona_trace.perception.interfaces import (
    BodyEmbedder,
    DetectedFace,
    FaceDetector,
    FaceEmbedder,
    LivenessChecker,
)


def _select_providers(use_gpu: bool) -> list[str]:
    if use_gpu:
        available = ort.get_available_providers()
        for p in ("TensorrtExecutionProvider", "CUDAExecutionProvider"):
            if p in available:
                return [p, "CPUExecutionProvider"]
    return ["CPUExecutionProvider"]


def _nms(
    boxes: NDArray[np.float32], scores: NDArray[np.float32], iou_thresh: float = 0.4
) -> list[int]:
    x1, y1, x2, y2 = boxes[:, 0], boxes[:, 1], boxes[:, 2], boxes[:, 3]
    areas = (x2 - x1 + 1.0) * (y2 - y1 + 1.0)
    order = scores.argsort()[::-1]
    keep: list[int] = []
    while order.size > 0:
        i = int(order[0])
        keep.append(i)
        xx1 = np.maximum(x1[i], x1[order[1:]])
        yy1 = np.maximum(y1[i], y1[order[1:]])
        xx2 = np.minimum(x2[i], x2[order[1:]])
        yy2 = np.minimum(y2[i], y2[order[1:]])
        w = np.maximum(0.0, xx2 - xx1 + 1.0)
        h = np.maximum(0.0, yy2 - yy1 + 1.0)
        inter = w * h
        ovr = inter / (areas[i] + areas[order[1:]] - inter)
        order = order[np.where(ovr <= iou_thresh)[0] + 1]
    return keep


_ARCFACE_DST = np.array(
    [
        [38.2946, 51.6963],
        [73.5318, 51.5014],
        [56.0252, 71.7366],
        [41.5493, 92.3655],
        [70.7299, 92.2041],
    ],
    dtype=np.float32,
)


def align_face(
    image: NDArray[np.uint8], landmarks: tuple[tuple[float, float], ...]
) -> NDArray[np.uint8]:
    """Align a face to 112x112 using 5-point similarity transform."""
    if len(landmarks) != 5:
        return cv2.resize(image, (112, 112)).astype(np.uint8)
    src = np.array(landmarks, dtype=np.float32)
    m, _ = cv2.estimateAffinePartial2D(src, _ARCFACE_DST, method=cv2.LMEDS)
    if m is None:
        return cv2.resize(image, (112, 112)).astype(np.uint8)
    return cv2.warpAffine(image, m, (112, 112), borderValue=0.0).astype(np.uint8)


class OnnxFaceDetector(FaceDetector):
    """SCRFD ONNX face detector (3 strides: 8, 16, 32, letterbox, RGB, 5 landmarks, NMS)."""

    def __init__(
        self, model_path: str | Path, *, use_gpu: bool = False, conf_thresh: float = 0.5
    ) -> None:
        self._session = ort.InferenceSession(str(model_path), providers=_select_providers(use_gpu))
        self._input_name = self._session.get_inputs()[0].name
        self._conf_thresh = conf_thresh

    def detect(self, image: NDArray[np.uint8]) -> list[DetectedFace]:
        h_orig, w_orig = image.shape[:2]
        input_size = 640
        scale = min(input_size / w_orig, input_size / h_orig)
        nw, nh = int(w_orig * scale), int(h_orig * scale)
        resized = cv2.resize(image, (nw, nh))
        canvas = np.zeros((input_size, input_size, 3), dtype=np.uint8)
        canvas[:nh, :nw] = resized
        rgb = cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB).astype(np.float32)
        blob = (np.transpose(rgb, (2, 0, 1))[None, ...] - 127.5) / 128.0
        outputs = self._session.run(None, {self._input_name: blob})

        if len(outputs) < 9:
            return []

        strides = (8, 16, 32)
        all_boxes: list[NDArray[np.float32]] = []
        all_scores: list[NDArray[np.float32]] = []
        all_kps: list[NDArray[np.float32]] = []

        for idx, stride in enumerate(strides):
            scores = outputs[idx].reshape(-1)
            bbox_preds = outputs[idx + 3].reshape(-1, 4) * stride
            kps_preds = outputs[idx + 6].reshape(-1, 10) * stride
            fh, fw = input_size // stride, input_size // stride
            yv, xv = np.mgrid[:fh, :fw]
            centers = np.stack([xv, yv], axis=-1).reshape(-1, 2).astype(np.float32) * stride
            centers = np.repeat(centers, 2, axis=0)  # 2 anchors per cell

            keep_idx = np.where(scores >= self._conf_thresh)[0]
            if keep_idx.size == 0:
                continue
            c = centers[keep_idx]
            bp = bbox_preds[keep_idx]
            boxes = np.stack(
                [c[:, 0] - bp[:, 0], c[:, 1] - bp[:, 1], c[:, 0] + bp[:, 2], c[:, 1] + bp[:, 3]],
                axis=-1,
            )
            kp = kps_preds[keep_idx].reshape(-1, 5, 2) + c[:, None, :]
            all_boxes.append(boxes / scale)
            all_scores.append(scores[keep_idx])
            all_kps.append(kp / scale)

        if not all_boxes:
            return []
        boxes_cat = np.concatenate(all_boxes, axis=0).astype(np.float32)
        scores_cat = np.concatenate(all_scores, axis=0).astype(np.float32)
        kps_cat = np.concatenate(all_kps, axis=0).astype(np.float32)

        keep = _nms(boxes_cat, scores_cat, iou_thresh=0.4)
        faces: list[DetectedFace] = []
        for i in keep:
            b = boxes_cat[i]
            lms = tuple((float(p[0]), float(p[1])) for p in kps_cat[i])
            faces.append(
                DetectedFace(
                    bbox=(float(b[0]), float(b[1]), float(b[2]), float(b[3])),
                    confidence=float(scores_cat[i]),
                    landmarks=lms,
                )
            )
        return faces


class OnnxFaceEmbedder(FaceEmbedder):
    """ArcFace-style 512-d ONNX face embedder (expects 112x112 RGB)."""

    def __init__(self, model_path: str | Path, *, use_gpu: bool = False) -> None:
        self._session = ort.InferenceSession(str(model_path), providers=_select_providers(use_gpu))
        self._input_name = self._session.get_inputs()[0].name

    def embed(self, face_crop: NDArray[np.uint8]) -> NDArray[np.float32]:
        resized = cv2.resize(face_crop, (112, 112))
        rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB).astype(np.float32)
        blob = (np.transpose(rgb, (2, 0, 1))[None, ...] - 127.5) / 128.0
        vec = self._session.run(None, {self._input_name: blob})[0][0].astype(np.float32)
        norm = float(np.linalg.norm(vec))
        return vec / norm if norm > 0 else vec


class MockFaceDetector(FaceDetector):
    """Deterministic face detector for CPU dev/sim tests without model weights."""

    def detect(self, image: NDArray[np.uint8]) -> list[DetectedFace]:
        h, w = image.shape[:2]
        # Detect a synthetic face in the center if image has non-zero variance
        if float(image.std()) < 1.0:
            return []
        cx, cy = w * 0.5, h * 0.4
        bw, bh = min(w, h) * 0.25, min(w, h) * 0.3
        return [
            DetectedFace(
                bbox=(cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2),
                confidence=0.95,
            )
        ]


class MockFaceEmbedder(FaceEmbedder):
    """Deterministic 512-d L2-normalised embedder for CPU dev/sim tests."""

    def embed(self, face_crop: NDArray[np.uint8]) -> NDArray[np.float32]:
        seed = int(face_crop.mean() * 1000) % (2**31 - 1)
        rng = np.random.default_rng(seed)
        vec = rng.standard_normal(512).astype(np.float32)
        norm = float(np.linalg.norm(vec))
        return vec / norm if norm > 0 else vec


class OnnxLivenessChecker(LivenessChecker):
    """Passive liveness ONNX adapter (e.g. MiniFASNet)."""

    def __init__(
        self, model_path: str | Path, *, use_gpu: bool = False, threshold: float = 0.5
    ) -> None:
        self._session = ort.InferenceSession(str(model_path), providers=_select_providers(use_gpu))
        self._input_name = self._session.get_inputs()[0].name
        self._threshold = threshold

    def check(self, face_crop: NDArray[np.uint8]) -> tuple[bool, float]:
        resized = cv2.resize(face_crop, (80, 80)).astype(np.float32) / 255.0
        blob = np.transpose(resized, (2, 0, 1))[None, ...]
        logits = self._session.run(None, {self._input_name: blob})[0][0]
        score = float(logits[1]) if len(logits) > 1 else float(logits[0])
        return (score >= self._threshold, score)


class OnnxBodyEmbedder(BodyEmbedder):
    """OSNet-style ONNX body re-ID embedder."""

    def __init__(self, model_path: str | Path, *, use_gpu: bool = False) -> None:
        self._session = ort.InferenceSession(str(model_path), providers=_select_providers(use_gpu))
        self._input_name = self._session.get_inputs()[0].name

    def embed(self, body_crop: NDArray[np.uint8]) -> NDArray[np.float32]:
        resized = cv2.resize(body_crop, (128, 256)).astype(np.float32) / 255.0
        blob = np.transpose(resized, (2, 0, 1))[None, ...]
        vec = self._session.run(None, {self._input_name: blob})[0][0].astype(np.float32)
        norm = float(np.linalg.norm(vec))
        return vec / norm if norm > 0 else vec
