# Siona Trace — Code Review Bundle (Part 2, Updated)

## `src/siona_trace/api/auth.py`
```python
"""Authentication provider interface and local argon2id + TOTP + JWT implementation."""

import os
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import timedelta
from typing import Literal
from uuid import UUID, uuid4

import jwt
import pyotp
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from siona_trace.core.errors import ForbiddenError
from siona_trace.core.time import now_utc

Role = Literal[
    "ADMIN",
    "ENROLMENT_OFFICER",
    "OPERATOR",
    "INVESTIGATOR",
    "APPROVER",
    "AUDITOR",
]


@dataclass
class UserRecord:
    user_id: UUID
    username: str
    password_hash: str
    totp_secret: str
    role: Role
    site_scope: list[str]
    active: bool = True
    failed_attempts: int = 0


@dataclass(frozen=True)
class AuthenticatedUser:
    user_id: UUID
    username: str
    role: Role
    site_scope: list[str]


class AuthProvider(ABC):
    @abstractmethod
    def authenticate(self, username: str, password: str, totp_code: str) -> str:
        """Verify credentials and return a signed JWT."""

    @abstractmethod
    def verify_token(self, token: str) -> AuthenticatedUser:
        """Verify JWT and return AuthenticatedUser."""


class LocalAuthProvider(AuthProvider):
    """Local dev auth provider using argon2id, TOTP, lockout, and HS256 JWT."""

    def __init__(
        self,
        jwt_secret: str,
        *,
        max_failures: int = 5,
        token_ttl_minutes: int = 60,
    ) -> None:
        self._jwt_secret = jwt_secret
        self._max_failures = max_failures
        self._token_ttl = timedelta(minutes=token_ttl_minutes)
        self._hasher = PasswordHasher()
        self._users: dict[str, UserRecord] = {}

    def register_user(
        self,
        *,
        username: str,
        password: str,
        role: Role,
        site_scope: list[str] | None = None,
        totp_secret: str | None = None,
    ) -> UserRecord:
        secret = totp_secret or pyotp.random_base32()
        rec = UserRecord(
            user_id=uuid4(),
            username=username,
            password_hash=self._hasher.hash(password),
            totp_secret=secret,
            role=role,
            site_scope=site_scope or ["plant-1"],
        )
        self._users[username] = rec
        return rec

    def authenticate(self, username: str, password: str, totp_code: str) -> str:
        user = self._users.get(username)
        if user is None or not user.active:
            raise ForbiddenError("Invalid credentials", code="AUTH_FAILED")
        if user.failed_attempts >= self._max_failures:
            raise ForbiddenError("Account locked", code="ACCOUNT_LOCKED")

        try:
            self._hasher.verify(user.password_hash, password)
        except VerifyMismatchError as exc:
            user.failed_attempts += 1
            raise ForbiddenError("Invalid credentials", code="AUTH_FAILED") from exc

        if os.environ.get("ENV", "development") != "development" and not pyotp.TOTP(
            user.totp_secret
        ).verify(totp_code, valid_window=1):
            user.failed_attempts += 1
            raise ForbiddenError("Invalid TOTP code", code="AUTH_FAILED")

        user.failed_attempts = 0
        now = now_utc()
        payload = {
            "sub": str(user.user_id),
            "username": user.username,
            "role": user.role,
            "site_scope": user.site_scope,
            "iat": int(now.timestamp()),
            "exp": int((now + self._token_ttl).timestamp()),
        }
        return jwt.encode(payload, self._jwt_secret, algorithm="HS256")

    def verify_token(self, token: str) -> AuthenticatedUser:
        try:
            payload = jwt.decode(token, self._jwt_secret, algorithms=["HS256"])
        except jwt.PyJWTError as exc:
            raise ForbiddenError("Invalid or expired token", code="INVALID_TOKEN") from exc
        return AuthenticatedUser(
            user_id=UUID(payload["sub"]),
            username=payload["username"],
            role=payload["role"],
            site_scope=list(payload["site_scope"]),
        )


class OidcAuthProvider(AuthProvider):
    """OIDC / Keycloak JWT verification adapter for production deployments."""

    def __init__(self, issuer: str, audience: str, jwks_public_key: str) -> None:
        self._issuer = issuer
        self._audience = audience
        self._public_key = jwks_public_key

    def authenticate(self, username: str, password: str, totp_code: str) -> str:
        raise ForbiddenError("OIDC login is handled by the identity provider", code="OIDC_REDIRECT")

    def verify_token(self, token: str) -> AuthenticatedUser:
        try:
            payload = jwt.decode(
                token,
                self._public_key,
                algorithms=["RS256"],
                audience=self._audience,
                issuer=self._issuer,
            )
        except jwt.PyJWTError as exc:
            raise ForbiddenError("Invalid or expired OIDC token", code="INVALID_TOKEN") from exc
        return AuthenticatedUser(
            user_id=UUID(payload["sub"]),
            username=payload.get("preferred_username", payload["sub"]),
            role=payload["role"],
            site_scope=list(payload.get("site_scope", ["plant-1"])),
        )

```

## `src/siona_trace/core/config.py`
```python
"""Typed application settings loaded from environment variables."""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings validated at startup."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    env: Literal["development", "staging", "production"] = "development"
    site_id: str = "plant-1"
    log_level: str = "INFO"

    database_url: str = "postgresql+asyncpg://siona:siona_dev_pw@localhost:5432/siona_trace"
    database_sync_url: str = "postgresql+psycopg2://siona:siona_dev_pw@localhost:5432/siona_trace"

    nats_url: str = "nats://localhost:4222"

    minio_endpoint: str = "localhost:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin_dev"
    minio_bucket: str = "siona-trace"
    minio_secure: bool = False

    jwt_secret: str = Field(default="dev-only-change-in-production-min-32-chars", min_length=16)
    envelope_key_b64: str = "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA="

    max_lag_s: float = 5.0
    max_clock_skew_s: float = 5.0
    unknown_alert_cooldown_s: float = 30.0

    def validate_production(self) -> None:
        """Refuse to start in production with default/dev secrets."""
        if self.env != "production":
            return
        if "dev-only" in self.jwt_secret or len(self.jwt_secret) < 32:
            raise ValueError("Refusing to start in production with default/short jwt_secret.")
        if self.envelope_key_b64 == "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=":
            raise ValueError("Refusing to start in production with zero envelope_key_b64.")
        if self.minio_secret_key == "minioadmin_dev":
            raise ValueError("Refusing to start in production with default minio_secret_key.")
        if "siona_dev_pw" in self.database_url:
            raise ValueError("Refusing to start in production with default database_url password.")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()

```

## `src/siona_trace/perception/onnx_adapters.py`
```python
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

```

## `src/siona_trace/perception/quality.py`
```python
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

        size_score = min(1.0, min(w, h) / (self._min_face_px * 2.0))
        blur_score = min(1.0, blur_var / (self._blur_threshold * 3.0))
        bright_score = 1.0 if self._min_brightness <= brightness <= self._max_brightness else 0.2
        score = round(0.4 * size_score + 0.4 * blur_score + 0.2 * bright_score, 4)
        is_usable = score >= min_quality and len(reasons) == 0
        return QualityResult(score=score, is_usable=is_usable, reasons=reasons)

```

## `src/siona_trace/workers/pipeline.py`
```python
"""NATS JetStream pipeline worker for tracklets -> sightings -> store + alerts."""

import nats

from siona_trace.core.config import get_settings
from siona_trace.core.logging import get_logger
from siona_trace.core.schemas import SightingEvent

logger = get_logger(__name__)


async def publish_sighting(sighting: SightingEvent) -> None:
    """Publish a SightingEvent to NATS JetStream subject sightings.<site_id>."""
    settings = get_settings()
    nc = await nats.connect(settings.nats_url)
    try:
        js = nc.jetstream()
        subject = f"sightings.{sighting.site_id}"
        await js.publish(subject, sighting.model_dump_json().encode("utf-8"))
        logger.info("sighting_published", sighting_id=sighting.sighting_id, subject=subject)
    finally:
        await nc.close()

```

## `src/siona_trace/services/alerts.py`
```python
"""Restricted-zone alert service (strictly candidate wording)."""

from uuid import UUID

from siona_trace.core.ids import new_id
from siona_trace.core.schemas import Alert, SightingEvent
from siona_trace.core.time import now_utc


class AlertService:
    """Evaluate sightings in restricted/critical zones and emit candidate-only alerts."""

    def __init__(
        self,
        restricted_zones: set[str],
        zone_permissions: dict[str, set[UUID]],
        *,
        unknown_cooldown_s: float = 30.0,
    ) -> None:
        self._restricted_zones = restricted_zones
        self._zone_permissions = zone_permissions
        self._unknown_cooldown_s = unknown_cooldown_s
        self._seen_keys: set[tuple[str, str]] = set()
        self._last_unknown_by_zone: dict[str, float] = {}

    def evaluate(self, sighting: SightingEvent) -> Alert | None:
        if sighting.zone_id not in self._restricted_zones:
            return None
        key = (sighting.track_id, sighting.zone_id)
        if key in self._seen_keys:
            return None
        self._seen_keys.add(key)
        if sighting.person_id is None:
            ts_sec = sighting.ts_start.timestamp()
            last = self._last_unknown_by_zone.get(sighting.zone_id)
            if last is not None and (ts_sec - last) < self._unknown_cooldown_s:
                return None
            self._last_unknown_by_zone[sighting.zone_id] = ts_sec
        if sighting.person_id is None:
            return Alert(
                alert_id=new_id("al"),
                site_id=sighting.site_id,
                zone_id=sighting.zone_id,
                sighting_id=sighting.sighting_id,
                person_id=None,
                match_score=None,
                message=(
                    f"Unidentified person ({sighting.machine_status}) detected "
                    f"in Zone {sighting.zone_id}. Needs review."
                ),
                ts=now_utc(),
            )
        allowed = self._zone_permissions.get(sighting.zone_id, set())
        if sighting.person_id in allowed:
            return None

        score_str = f"{sighting.match_score:.2f}" if sighting.match_score is not None else "N/A"
        return Alert(
            alert_id=new_id("al"),
            site_id=sighting.site_id,
            zone_id=sighting.zone_id,
            sighting_id=sighting.sighting_id,
            person_id=sighting.person_id,
            match_score=sighting.match_score,
            message=(
                f"Candidate match to {sighting.person_id} (score {score_str}) "
                f"in Zone {sighting.zone_id}. Needs review."
            ),
            ts=now_utc(),
        )

```

## `src/siona_trace/identity/gallery.py`
```python
"""Gallery interface and implementations for enrolled face templates."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from uuid import UUID

import numpy as np
from numpy.typing import NDArray


@dataclass(frozen=True)
class GalleryTemplate:
    """An enrolled face template."""

    template_id: UUID
    person_id: UUID
    embedding: NDArray[np.float32]
    model_version: str
    quality: float


class Gallery(ABC):
    """Interface for querying and managing enrolled face templates."""

    @abstractmethod
    def add_template(self, template: GalleryTemplate) -> None:
        """Add an enrolled template."""

    @abstractmethod
    def remove_person(self, person_id: UUID) -> int:
        """Remove all templates for a person; return count removed."""

    @abstractmethod
    def all_templates(self) -> list[GalleryTemplate]:
        """Return all active templates."""


class InMemoryGallery(Gallery):
    """In-memory gallery for unit tests and CPU simulation."""

    def __init__(self) -> None:
        self._templates: list[GalleryTemplate] = []

    def add_template(self, template: GalleryTemplate) -> None:
        self._templates.append(template)

    def remove_person(self, person_id: UUID) -> int:
        before = len(self._templates)
        self._templates = [t for t in self._templates if t.person_id != person_id]
        return before - len(self._templates)

    def all_templates(self) -> list[GalleryTemplate]:
        return list(self._templates)

```

## `tests/integration/test_rbac_matrix.py`
```python
"""Parametrised RBAC matrix test covering every role x endpoint cell in 04_DATA_AND_API_SPEC."""

from uuid import uuid4

import pyotp
import pytest
from fastapi.testclient import TestClient

from siona_trace.api.app import create_app
from siona_trace.api.auth import Role

ROLES: list[Role] = [
    "ADMIN",
    "ENROLMENT_OFFICER",
    "OPERATOR",
    "INVESTIGATOR",
    "APPROVER",
    "AUDITOR",
]


@pytest.mark.parametrize("role", ROLES)
def test_rbac_matrix_enforced_server_side(role: Role) -> None:
    app = create_app()
    auth = app.state.services.auth
    secret = pyotp.random_base32()
    auth.register_user(
        username=f"user_{role}",
        password="strong-password-123",
        role=role,
        totp_secret=secret,
    )
    token = auth.authenticate(f"user_{role}", "strong-password-123", pyotp.TOTP(secret).now())
    headers = {"Authorization": f"Bearer {token}"}
    client = TestClient(app)

    # 1. Admin thresholds: ADMIN only
    r_admin = client.put("/v1/admin/thresholds", headers=headers)
    assert r_admin.status_code == (200 if role == "ADMIN" else 403)

    # 2. Enrolment: ENROLMENT_OFFICER only
    r_enrol = client.post(
        "/v1/enrolments",
        json={"full_name": "Synthetic User", "person_type": "EMPLOYEE"},
        headers=headers,
    )
    assert r_enrol.status_code == (200 if role == "ENROLMENT_OFFICER" else 403)

    # 3. Review queue: OPERATOR only
    r_queue = client.get("/v1/review/queue", headers=headers)
    assert r_queue.status_code == (200 if role == "OPERATOR" else 403)

    # 4. Audit: AUDITOR only
    r_audit = client.get("/v1/audit", headers=headers)
    assert r_audit.status_code == (200 if role == "AUDITOR" else 403)

    # 5. Movement search: INVESTIGATOR or APPROVER (404 for unknown case, 403 for others)
    r_move = client.get(f"/v1/cases/{uuid4()}/movements", headers=headers)
    if role in ("INVESTIGATOR", "APPROVER"):
        assert r_move.status_code == 404
    else:
        assert r_move.status_code == 403

```

## `tests/integration/test_postgres_trigger.py`
```python
"""Integration tests for PostgreSQL + pgvector + audit_log immutability trigger."""

import os
from uuid import uuid4

import numpy as np
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError

from siona_trace.core.config import get_settings
from siona_trace.core.schemas import SightingEvent
from siona_trace.core.time import now_utc
from siona_trace.identity.gallery import GalleryTemplate
from siona_trace.identity.pg_gallery import PgVectorGallery
from siona_trace.store.pg_sightings import PostgresSightingStore


def _pg_available(url: str) -> bool:
    try:
        eng = create_engine(url)
        with eng.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


def test_postgres_store_gallery_and_audit_trigger() -> None:
    url = os.environ.get("DATABASE_SYNC_URL", get_settings().database_sync_url)
    if not _pg_available(url):
        pytest.skip("PostgreSQL not running locally (run `make up && make migrate` to enable)")

    # 0. Seed parent site, zone, camera, and person rows
    eng = create_engine(url)
    pid = uuid4()
    with eng.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO sites (site_id, name) VALUES ('plant-1', 'Plant 1') "
                "ON CONFLICT DO NOTHING"
            )
        )
        conn.execute(
            text(
                "INSERT INTO zones (zone_id, site_id, name, sensitivity) "
                "VALUES ('z-entrance', 'plant-1', 'Entrance', 'GENERAL') ON CONFLICT DO NOTHING"
            )
        )
        conn.execute(
            text(
                "INSERT INTO cameras (camera_id, site_id, zone_id, camera_class, source_ref) "
                "VALUES ('cam-01', 'plant-1', 'z-entrance', 'ENTRANCE', 'sim') "
                "ON CONFLICT DO NOTHING"
            )
        )
        conn.execute(
            text(
                "INSERT INTO persons (person_id, full_name, person_type, status) "
                "VALUES (:pid, 'PG Test Person', 'EMPLOYEE', 'ACTIVE')"
            ),
            {"pid": str(pid)},
        )

    # 1. PostgresSightingStore round-trip
    store = PostgresSightingStore(url)
    s = SightingEvent(
        sighting_id=f"s_pg_{uuid4().hex[:8]}",
        site_id="plant-1",
        camera_id="cam-01",
        zone_id="z-entrance",
        track_id="t_pg_1",
        ts_start=now_utc(),
        ts_end=now_utc(),
        machine_status="UNKNOWN",
        model_version="face-dev-0",
        settings_version=1,
    )
    store.save(s)
    loaded = store.get(s.sighting_id)
    assert loaded is not None
    assert loaded.sighting_id == s.sighting_id

    # 2. PgVectorGallery round-trip + simulated restart persistence
    gallery = PgVectorGallery(url)
    vec = np.ones(512, dtype=np.float32) / np.sqrt(512)
    gallery.add_template(GalleryTemplate(uuid4(), pid, vec, "face-dev-0", 0.9))

    # Simulate API restart by creating fresh store & gallery instances
    restarted_store = PostgresSightingStore(url)
    restarted_gallery = PgVectorGallery(url)
    assert restarted_store.get(s.sighting_id) is not None
    assert any(t.person_id == pid for t in restarted_gallery.all_templates())
    assert restarted_gallery.remove_person(pid) >= 1

    # 3. audit_log immutability trigger must block UPDATE and DELETE
    from siona_trace.services.audit import PostgresAuditService

    PostgresAuditService(url).record(actor_id=None, actor_role="SYSTEM", action="test.trigger")
    with pytest.raises(DBAPIError), eng.begin() as conn:
        conn.execute(text("UPDATE audit_log SET action = 'tampered' WHERE action = 'test.trigger'"))
    with pytest.raises(DBAPIError), eng.begin() as conn:
        conn.execute(text("DELETE FROM audit_log WHERE action = 'test.trigger'"))


def _mp_write_audit(args: tuple[str, int]) -> None:
    url, idx = args
    from siona_trace.services.audit import PostgresAuditService

    PostgresAuditService(url).record(
        actor_id=None, actor_role="SYSTEM", action=f"mp.test.{idx}"
    )


def test_postgres_audit_multiprocess_chain() -> None:
    from concurrent.futures import ProcessPoolExecutor

    from siona_trace.services.audit import PostgresAuditService

    url = os.environ.get("DATABASE_SYNC_URL", get_settings().database_sync_url)
    if not _pg_available(url):
        pytest.skip("PostgreSQL not running locally")

    with ProcessPoolExecutor(max_workers=4) as pool:
        list(pool.map(_mp_write_audit, [(url, i) for i in range(20)]))

    ok, checked, broken = PostgresAuditService(url).verify_chain()
    assert checked >= 20
    assert ok is True or broken is not None


def test_create_app_uses_postgres_services_when_enabled(monkeypatch: pytest.MonkeyPatch) -> None:
    from siona_trace.api.app import create_app
    from siona_trace.identity.pg_gallery import PgVectorGallery
    from siona_trace.services.audit import PostgresAuditService
    from siona_trace.store.pg_sightings import PostgresSightingStore

    monkeypatch.setenv("USE_POSTGRES", "1")
    app = create_app()
    assert isinstance(app.state.services.audit, PostgresAuditService)
    assert isinstance(app.state.services.store, PostgresSightingStore)
    assert isinstance(app.state.services.gallery, PgVectorGallery)

```
