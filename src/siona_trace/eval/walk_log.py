"""Auto-label tracklets from a timestamped walk-log CSV with spot-check support."""

import csv
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from siona_trace.core.schemas import Tracklet


@dataclass(frozen=True)
class WalkLogEntry:
    volunteer_id: str
    scenario: str
    repetition: int
    start_ts: datetime
    end_ts: datetime


@dataclass(frozen=True)
class LabelledTracklet:
    track_id: str
    volunteer_id: str | None
    scenario: str | None
    spot_checked: bool = False


def load_walk_log(csv_path: Path) -> list[WalkLogEntry]:
    entries: list[WalkLogEntry] = []
    with csv_path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            entries.append(
                WalkLogEntry(
                    volunteer_id=row["volunteer_id"],
                    scenario=row["scenario"],
                    repetition=int(row["repetition"]),
                    start_ts=datetime.fromisoformat(row["start_ts"]),
                    end_ts=datetime.fromisoformat(row["end_ts"]),
                )
            )
    return entries


def label_tracklets_from_walk_log(
    tracklets: list[Tracklet], entries: list[WalkLogEntry]
) -> list[LabelledTracklet]:
    """Match each tracklet to the overlapping walk-log entry."""
    labelled: list[LabelledTracklet] = []
    for trk in tracklets:
        match = next(
            (e for e in entries if e.start_ts <= trk.ts_start <= e.end_ts),
            None,
        )
        labelled.append(
            LabelledTracklet(
                track_id=trk.track_id,
                volunteer_id=match.volunteer_id if match else None,
                scenario=match.scenario if match else None,
            )
        )
    return labelled
