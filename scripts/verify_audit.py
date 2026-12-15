"""CLI tool to verify the integrity of the hash-chained audit log."""

import sys

from siona_trace.services.audit import AuditService


def main() -> None:
    svc = AuditService()
    ok, checked, broken_id = svc.verify_chain()
    if ok:
        print(f"Audit chain OK ({checked} rows checked)")
        sys.exit(0)
    print(f"Audit chain BROKEN at row id={broken_id} (checked {checked})")
    sys.exit(1)


if __name__ == "__main__":
    main()
