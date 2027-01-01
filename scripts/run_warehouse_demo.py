"""Start a loopback-only synthetic warehouse workspace. Never connect real cameras."""

import os
import secrets
from datetime import timedelta

import uvicorn

from siona_trace.api.app import WAREHOUSE_EVENT_VERSION, create_app
from siona_trace.api.auth import Role
from siona_trace.core.ids import new_id
from siona_trace.core.schemas import SightingEvent
from siona_trace.core.time import now_utc


def main() -> None:
    os.environ.update(
        ENV="development",
        CAMERA_MODE="warehouse",
        USE_POSTGRES="0",
        JWT_SECRET=secrets.token_urlsafe(48),
    )
    app = create_app()
    services = app.state.services
    demo_password = os.environ.get("WAREHOUSE_DEMO_PASSWORD") or secrets.token_urlsafe(18)
    accounts: dict[str, Role] = {
        "demo-investigator": "INVESTIGATOR",
        "demo-approver": "APPROVER",
        "demo-auditor": "AUDITOR",
        "demo-admin": "ADMIN",
    }
    for username, role in accounts.items():
        services.auth.register_user(
            username=username, password=demo_password, role=role, site_scope=["plant-1"]
        )

    now = now_utc()
    for minutes_ago, event_type in [(20, "MOTION"), (5, "RECORDER_MARKER")]:
        event_id = new_id("event")
        ts = now - timedelta(minutes=minutes_ago)
        services.store.save(
            SightingEvent(
                sighting_id=event_id,
                site_id="plant-1",
                zone_id="loading-bay",
                camera_id="demo-loading-bay",
                track_id=event_id,
                ts_start=ts,
                ts_end=ts,
                machine_status="UNKNOWN",
                model_version=WAREHOUSE_EVENT_VERSION,
                settings_version=1,
                evidence=[event_type],
            )
        )
    print("Synthetic warehouse workspace, loopback only. Accounts:", ", ".join(accounts))
    if not os.environ.get("WAREHOUSE_DEMO_PASSWORD"):
        print("One-run demo password:", demo_password)
    uvicorn.run(app, host="127.0.0.1", port=8000)


if __name__ == "__main__":
    main()
