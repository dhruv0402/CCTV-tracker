"""Seed Siona Trace state from sim/output/ (layout, employees, visitors)."""

import argparse
import csv
import json
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID, uuid5

SIM_NAMESPACE = UUID("12345678-1234-5678-1234-567812345678")


def sim_uuid(key: str) -> UUID:
    """Deterministic UUID for a simulation ID."""
    return uuid5(SIM_NAMESPACE, key)


@dataclass
class SeededWorld:
    site_id: str
    excluded_zones: set[str]
    employee_code_to_pid: dict[str, UUID]
    visitor_codes: set[str]


def load_sim_world(sim_dir: Path = Path("sim/output")) -> SeededWorld:
    layout = json.loads((sim_dir / "factory_layout.json").read_text(encoding="utf-8"))
    site_id = layout.get("site_id", "plant-1")
    excluded_zones = {
        z["zone_id"] for z in layout.get("zones", []) if not z.get("recognition_enabled", True)
    }

    emp_map: dict[str, UUID] = {}
    with (sim_dir / "employees.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            code = row["employee_code"]
            pid_str = row.get("person_id")
            emp_map[code] = UUID(pid_str) if pid_str else sim_uuid(code)

    vis_codes: set[str] = set()
    with (sim_dir / "visitors.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            vis_codes.add(row.get("visitor_id") or row.get("employee_code", ""))

    return SeededWorld(
        site_id=site_id,
        excluded_zones=excluded_zones,
        employee_code_to_pid=emp_map,
        visitor_codes=vis_codes,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed Siona Trace from sim/output/")
    parser.add_argument("--sim-dir", type=Path, default=Path("sim/output"))
    args = parser.parse_args()
    world = load_sim_world(args.sim_dir)
    print(
        f"Seeded site={world.site_id}: {len(world.employee_code_to_pid)} employees "
        f"(consent=SIMULATED), {len(world.visitor_codes)} visitors (unenrolled), "
        f"{len(world.excluded_zones)} excluded zones."
    )


if __name__ == "__main__":
    main()
