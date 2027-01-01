"""Scan a local recorder export. Optional loopback import sends timestamps only."""

import argparse
import getpass
import json
import os
import sys
from dataclasses import asdict
from datetime import datetime, timedelta
from http.client import HTTPConnection, HTTPException
from pathlib import Path

from siona_trace.perception.warehouse_search import scan_video


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--started-at", required=True, help="Recorder export start, ISO 8601")
    parser.add_argument("--site", required=True)
    parser.add_argument("--camera", required=True)
    parser.add_argument("--zone", required=True)
    parser.add_argument("--roi", type=float, nargs=4, default=(0.0, 0.0, 1.0, 1.0))
    parser.add_argument("--import-local", action="store_true", help="Post to local pilot API")
    args = parser.parse_args()

    try:
        started = datetime.fromisoformat(args.started_at)
        if started.utcoffset() is None:
            raise ValueError("--started-at must include a UTC offset")
        result = scan_video(args.video, roi=tuple(args.roi))
    except (ValueError, OSError, OverflowError) as exc:
        print(f"Search did not complete: {exc}", file=sys.stderr)
        return 2
    events = [
        {
            "site_id": args.site,
            "camera_id": args.camera,
            "zone_id": args.zone,
            "ts_start": (started + timedelta(seconds=w.start_s)).isoformat(),
            "ts_end": (started + timedelta(seconds=w.end_s)).isoformat(),
            "event_type": "PACKAGE_CANDIDATE",
        }
        for w in result.windows
    ]
    print(json.dumps({"scan": asdict(result), "events": events}, indent=2))
    if not args.import_local or not events:
        return 0
    token = os.getenv("SIONA_WAREHOUSE_TOKEN") or getpass.getpass("Local admin token: ")
    conn = HTTPConnection("127.0.0.1", 8000, timeout=5)
    imported = 0
    try:
        for event in events:
            conn.request(
                "POST",
                "/v1/camera-events",
                body=json.dumps(event),
                headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"},
            )
            response = conn.getresponse()
            if response.status != 201:
                print(
                    f"Import stopped after {imported}/{len(events)} events: "
                    f"HTTP {response.status}.",
                    file=sys.stderr,
                )
                return 3
            imported += 1
            response.read()
    except (OSError, HTTPException):
        print(
            f"Import stopped after {imported}/{len(events)} confirmed events; "
            "the final request may have been accepted. Replaying identical metadata is safe.",
            file=sys.stderr,
        )
        return 3
    finally:
        conn.close()
    print(f"Imported {imported} candidate intervals to the loopback API.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
