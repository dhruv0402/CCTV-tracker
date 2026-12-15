"""Verified deletion script for Tier 4 mini-pilot data (no PII in deletion log)."""

import argparse
import json
import shutil
from pathlib import Path

from siona_trace.core.time import now_utc


def purge_pilot_directory(pilot_dir: Path, deletion_log: Path) -> dict[str, object]:
    """Remove crops, clips, embeddings, and caches; write PII-free deletion receipt."""
    removed_files = 0
    if pilot_dir.exists():
        for p in pilot_dir.rglob("*"):
            if p.is_file():
                removed_files += 1
        shutil.rmtree(pilot_dir)

    receipt = {
        "action": "pilot_data.purged",
        "purged_at": now_utc().isoformat(),
        "files_deleted": removed_files,
        "verified_absent": not pilot_dir.exists(),
    }
    deletion_log.parent.mkdir(parents=True, exist_ok=True)
    with deletion_log.open("a", encoding="utf-8") as f:
        f.write(json.dumps(receipt) + "\n")
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser(description="Purge Tier 4 mini-pilot data.")
    parser.add_argument("--pilot-dir", type=Path, default=Path("data/pilot"))
    parser.add_argument("--log", type=Path, default=Path("data/pilot_deletion_log.jsonl"))
    args = parser.parse_args()
    receipt = purge_pilot_directory(args.pilot_dir, args.log)
    print(f"Purged {receipt['files_deleted']} files (verified_absent={receipt['verified_absent']})")


if __name__ == "__main__":
    main()
