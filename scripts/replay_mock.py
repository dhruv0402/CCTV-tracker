"""Replay mock_sightings.jsonl and door_events.jsonl into Siona Trace."""

import argparse
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from uuid import UUID

from scripts.seed_from_sim import SeededWorld, load_sim_world

from siona_trace.core.schemas import DoorEvent, SightingEvent
from siona_trace.identity.door_fusion import fuse_door_events
from siona_trace.store.sightings import InMemorySightingStore


def replay_to_store(
    sim_dir: Path,
    store: InMemorySightingStore,
    world: SeededWorld,
    *,
    speed: float = 0.0,
    instant: bool = True,
) -> tuple[int, int]:
    """Replay mock_sightings.jsonl and door_events.jsonl. Returns (stored, dropped_excluded)."""
    if os.environ.get("ENV") == "production":
        raise RuntimeError("Refusing to run mock replay when ENV=production.")

    door_events: list[DoorEvent] = []
    door_path = sim_dir / "door_events.jsonl"
    if door_path.exists():
        for line in door_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            raw = json.loads(line)
            door_events.append(
                DoorEvent(
                    door_id=raw["door_id"],
                    site_id=raw.get("site_id", world.site_id),
                    employee_code=raw["employee_code"],
                    ts=datetime.fromisoformat(raw["ts"]),
                    result=raw["result"],
                )
            )

    stored = 0
    dropped = 0
    for line in (sim_dir / "mock_sightings.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        raw = json.loads(line)
        if raw["zone_id"] in world.excluded_zones:
            dropped += 1
            continue

        raw_pid = raw.get("person_id")
        pid = UUID(raw_pid) if raw_pid else None
        status = raw.get("machine_status", "UNKNOWN")
        if pid is None and status in ("HIGH_CANDIDATE", "REVIEW_CANDIDATE"):
            status = "UNKNOWN"

        sighting = SightingEvent(
            sighting_id=raw["sighting_id"],
            site_id=raw.get("site_id", world.site_id),
            camera_id=raw["camera_id"],
            zone_id=raw["zone_id"],
            track_id=raw["track_id"],
            ts_start=datetime.fromisoformat(raw["ts_start"]),
            ts_end=datetime.fromisoformat(raw["ts_end"]),
            person_id=pid,
            machine_status=status,
            match_score=raw.get("match_score"),
            runner_up_score=raw.get("runner_up_score"),
            face_quality=raw.get("face_quality"),
            evidence=raw.get("evidence", ["face"]),
            flag_conflict=raw.get("flag_conflict", False),
            verification_state="UNVERIFIED",
            model_version="mock-0",
            settings_version=1,
        )
        sighting = fuse_door_events(sighting, door_events, world.employee_code_to_pid)
        store.save(sighting)
        stored += 1
        if not instant and speed > 0:
            time.sleep(0.001 / speed)

    return stored, dropped


def main() -> None:
    if os.environ.get("ENV") == "production":
        print("ERROR: Refusing to run mock replay when ENV=production.", file=sys.stderr)
        sys.exit(1)

    parser = argparse.ArgumentParser(description="Replay mock sightings and door events.")
    parser.add_argument("--sim-dir", type=Path, default=Path("sim/output"))
    parser.add_argument("--speed", type=float, default=100.0)
    parser.add_argument("--instant", action="store_true", default=True)
    args = parser.parse_args()

    world = load_sim_world(args.sim_dir)
    store = InMemorySightingStore()
    stored, dropped = replay_to_store(
        args.sim_dir, store, world, speed=args.speed, instant=args.instant
    )
    print(
        f"Replayed {stored} sightings (dropped {dropped} in excluded zones), model_version=mock-0"
    )


if __name__ == "__main__":
    main()
