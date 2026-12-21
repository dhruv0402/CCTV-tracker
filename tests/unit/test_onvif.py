from __future__ import annotations

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

from siona_trace.ingest.onvif import OnvifCameraAdapter, inject_rtsp_credentials


class _FakeMedia:
    def GetProfiles(self) -> list[SimpleNamespace]:
        return [SimpleNamespace(token="main_profile"), SimpleNamespace(token="sub_profile")]

    def GetStreamUri(self, req: dict[str, object]) -> SimpleNamespace:
        assert req["ProfileToken"] == "sub_profile"
        return SimpleNamespace(Uri="rtsp://192.168.1.50:554/Streaming/Channels/102")


class _FakeDevMgmt:
    def __init__(self, dt: datetime) -> None:
        self._dt = dt

    def GetSystemDateAndTime(self) -> SimpleNamespace:
        return SimpleNamespace(
            UTCDateTime=SimpleNamespace(
                Date=SimpleNamespace(Year=self._dt.year, Month=self._dt.month, Day=self._dt.day),
                Time=SimpleNamespace(
                    Hour=self._dt.hour, Minute=self._dt.minute, Second=self._dt.second
                ),
            )
        )


class _FakeOnvifClient:
    def __init__(self, dt: datetime) -> None:
        self._dt = dt

    def create_media_service(self) -> _FakeMedia:
        return _FakeMedia()

    def create_devicemgmt_service(self) -> _FakeDevMgmt:
        return _FakeDevMgmt(self._dt)


def test_onvif_stream_uri_and_clock_skew() -> None:
    now = datetime(2026, 12, 15, 12, 0, 10, tzinfo=UTC)
    cam_time = now - timedelta(seconds=3)
    adapter = OnvifCameraAdapter(
        "192.168.1.50",
        80,
        "admin",
        "secret123",
        client=_FakeOnvifClient(cam_time),
    )
    uri = adapter.get_stream_uri(prefer_substream=True)
    assert uri == "rtsp://admin:secret123@192.168.1.50:554/Streaming/Channels/102"
    assert adapter.check_clock_skew_s(now=now) == 3.0


def test_inject_rtsp_credentials() -> None:
    out = inject_rtsp_credentials("rtsp://10.0.0.5:554/stream1", "op", "pw")
    assert out == "rtsp://op:pw@10.0.0.5:554/stream1"
