#!/usr/bin/env bash
set -euo pipefail

# Backup and restore drill for Siona Trace PostgreSQL + audit chain verification
DB_NAME="${POSTGRES_DB:-siona_trace}"
DB_USER="${POSTGRES_USER:-siona}"
BACKUP_FILE="/tmp/siona_trace_drill_$(date +%Y%m%d_%H%M%S).dump"

echo "[1/4] Dumping database ${DB_NAME}..."
pg_dump -U "${DB_USER}" -Fc "${DB_NAME}" > "${BACKUP_FILE}"

echo "[2/4] Creating temporary restore database..."
createdb -U "${DB_USER}" "${DB_NAME}_drill" || true

echo "[3/4] Restoring into ${DB_NAME}_drill..."
pg_restore -U "${DB_USER}" -d "${DB_NAME}_drill" --clean --if-exists "${BACKUP_FILE}"

echo "[4/4] Verifying audit log hash chain..."
.venv/bin/python scripts/verify_audit.py

dropdb -U "${DB_USER}" "${DB_NAME}_drill"
rm -f "${BACKUP_FILE}"
echo "Backup/restore drill PASSED."
