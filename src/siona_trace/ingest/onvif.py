"""ONVIF Profile S/T adapter for RTSP stream URI resolution and clock-skew checks."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlparse, urlunparse


@dataclass(frozen=True)
class OnvifProfileInfo:
    token: str
    name: str
    width: int
    height: int
    fps: float


def inject_rtsp_credentials(rtsp_uri: str, username: str, password: str) -> str:
    """Insert username/password into an RTSP URI without logging secrets."""
    parsed = urlparse(rtsp_uri)
    host = parsed.hostname or ""
    port = f":{parsed.port}" if parsed.port else ""
    netloc = f"{username}:{password}@{host}{port}"
    return urlunparse(parsed._replace(netloc=netloc))


class OnvifCameraAdapter:
    """Lightweight ONVIF Profile S/T client wrapper (lazy-imports onvif-zeep)."""

    def __init__(
        self,
        host: str,
        port: int = 80,
        username: str = "",
        password: str = "",
        *,
        client: Any | None = None,
    ) -> None:
        self._host = host
        self._port = port
        self._username = username
        self._password = password
        self._client = client

    def _get_client(self) -> Any:
        if self._client is not None:
            return self._client
        try:
            from onvif import ONVIFCamera  # type: ignore[import-not-found]
        except ImportError as exc:
            raise RuntimeError(
                "onvif-zeep is required for live ONVIF discovery (pip install onvif-zeep)"
            ) from exc
        self._client = ONVIFCamera(self._host, self._port, self._username, self._password)
        return self._client

    def get_stream_uri(self, *, prefer_substream: bool = True) -> str:
        """Resolve the RTSP stream URI from ONVIF Media service."""
        cam = self._get_client()
        media = cam.create_media_service()
        profiles = media.GetProfiles()
        if not profiles:
            raise RuntimeError(f"No ONVIF media profiles found on {self._host}:{self._port}")

        chosen = profiles[-1] if (prefer_substream and len(profiles) > 1) else profiles[0]
        req = {
            "StreamSetup": {
                "Stream": "RTP-Unicast",
                "Transport": {"Protocol": "RTSP"},
            },
            "ProfileToken": chosen.token,
        }
        res = media.GetStreamUri(req)
        uri = str(res.Uri)
        if self._username and self._password and "@" not in uri:
            return inject_rtsp_credentials(uri, self._username, self._password)
        return uri

    def check_clock_skew_s(self, *, now: datetime | None = None) -> float:
        """Return absolute clock skew in seconds between camera UTC and local UTC."""
        cam = self._get_client()
        dev = cam.create_devicemgmt_service()
        dt_res = dev.GetSystemDateAndTime()
        utc_dt = dt_res.UTCDateTime
        cam_dt = datetime(
            utc_dt.Date.Year,
            utc_dt.Date.Month,
            utc_dt.Date.Day,
            utc_dt.Time.Hour,
            utc_dt.Time.Minute,
            utc_dt.Time.Second,
            tzinfo=UTC,
        )
        ref = now or datetime.now(UTC)
        return abs((cam_dt - ref).total_seconds())
