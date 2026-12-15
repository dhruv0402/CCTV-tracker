#!/usr/bin/env python3
"""Safeguard mutation check for Siona Trace.

Breaks one safeguard at a time, runs the test suite, and reports whether any test failed.
A SURVIVED mutation means no test guards that behaviour. Goal: zero survivors.

Usage (from the repo root, venv active, sim data generated):
    python scripts/mutation_check.py            # run all
    python scripts/mutation_check.py blurred    # run mutations whose label contains "blurred"

Files are restored after every mutation (also on Ctrl-C).
"""

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path.cwd()

APP = "src/siona_trace/api/app.py"
CASES = "src/siona_trace/services/cases.py"

MUTATIONS: list[tuple[str, str, str, str]] = [
    (
        "zone filter off",
        "src/siona_trace/ingest/zone_filter.py",
        "if frame.zone_id in excluded_zones:",
        "if False:",
    ),
    (
        "replay: excluded-zone drop off",
        "scripts/replay_mock.py",
        'if raw["zone_id"] in world.excluded_zones:',
        "if False:",
    ),
    (
        "door fusion = no-op",
        "src/siona_trace/identity/door_fusion.py",
        "if sighting.person_id is None:",
        "if True:",
    ),
    (
        "case scope: person intersect off",
        CASES,
        "if rec.scope_person_ids:\n            results = [s for s in results if s.person_id in rec.scope_person_ids]",
        "pass",
    ),
    (
        "case scope: zone intersect off",
        CASES,
        "if rec.scope_zone_ids:\n            results = [s for s in results if s.zone_id in rec.scope_zone_ids]",
        "pass",
    ),
    (
        "case scope: person OutOfScope check off",
        CASES,
        "if person_id is not None and rec.scope_person_ids and person_id not in rec.scope_person_ids:",
        "if False:",
    ),
    (
        "two-approver rule off",
        CASES,
        "needs_two = (rec.window_end - rec.window_start) > timedelta(days=self._long_window_days)",
        "needs_two = False",
    ),
    (
        "case expiry off",
        CASES,
        "if rec.expires_at is not None and rec.expires_at <= now_utc():",
        "if False:",
    ),
    ("SoD: opener may approve", CASES, "if rec.opened_by == approver_id:", "if False:"),
    (
        "SoD: proposer may sign off",
        CASES,
        "if rec.verdict_proposer_id == approver_id:",
        "if False:",
    ),
    (
        "insert-if-absent off (overwrite verdicts)",
        "src/siona_trace/store/sightings.py",
        "if sighting.sighting_id not in self._items:",
        "if True:",
    ),
    (
        "RBAC: investigator may decide case",
        APP,
        "def decide_case(\n        case_id: UUID,\n        body: CaseDecisionRequest,\n"
        '        user: AuthenticatedUser = Depends(require_roles("APPROVER")),',
        "def decide_case(\n        case_id: UUID,\n        body: CaseDecisionRequest,\n"
        '        user: AuthenticatedUser = Depends(require_roles("INVESTIGATOR", "APPROVER")),',
    ),
    (
        "RBAC: investigator may sign off verdict",
        APP,
        "def signoff_verdict(\n        case_id: UUID,\n        body: SignoffRequest,\n"
        '        user: AuthenticatedUser = Depends(require_roles("APPROVER")),',
        "def signoff_verdict(\n        case_id: UUID,\n        body: SignoffRequest,\n"
        '        user: AuthenticatedUser = Depends(require_roles("INVESTIGATOR", "APPROVER")),',
    ),
    (
        "RBAC: auditor may list alerts",
        APP,
        'def list_alerts(\n        _user: AuthenticatedUser = Depends(require_roles("OPERATOR", "INVESTIGATOR")),',
        "def list_alerts(\n        _user: AuthenticatedUser = "
        'Depends(require_roles("OPERATOR", "INVESTIGATOR", "AUDITOR")),',
    ),
    (
        "internal ingest open in prod/staging",
        APP,
        'if os.environ.get("ENV", settings.env) in ("production", "staging"):',
        "if False:",
    ),
    (
        "matcher margin ignored",
        "src/siona_trace/identity/matcher.py",
        "and (best_score - runner_up_score) >= thresholds.margin",
        "and True",
    ),
    ("thumbnails never blurred", APP, '"blurred": blurred,', '"blurred": False,'),
]


def run_tests() -> tuple[int, str]:
    r = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-x", "--no-header", "-p", "no:cacheprovider"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    fails = re.findall(r"^FAILED (\S+)", r.stdout, re.M)
    return r.returncode, (fails[0] if fails else "")


def main() -> int:
    pattern = sys.argv[1].lower() if len(sys.argv) > 1 else ""
    base_rc, _ = run_tests()
    if base_rc != 0:
        print("Baseline test run is not green; fix that before mutating.")
        return 2
    survived = caught = missing = 0
    for label, rel, old, new in MUTATIONS:
        if pattern and pattern not in label.lower():
            continue
        path = ROOT / rel
        original = path.read_text()
        if old not in original:
            print(f"NOT FOUND  {label}  (code changed; update this mutation)")
            missing += 1
            continue
        path.write_text(original.replace(old, new, 1))
        try:
            rc, first_fail = run_tests()
        finally:
            path.write_text(original)
        if rc:
            caught += 1
            print(f"CAUGHT     {label}  ->  {first_fail}")
        else:
            survived += 1
            print(f"SURVIVED   {label}")
    print(f"\ncaught={caught} survived={survived} not_found={missing}")
    return 1 if survived or missing else 0


if __name__ == "__main__":
    raise SystemExit(main())
