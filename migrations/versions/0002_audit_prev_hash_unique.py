"""Add unique constraint on audit_log.prev_hash to prevent chain forks.

Revision ID: 0002_audit_prev_hash_unique
Revises: 0001_baseline
Create Date: 2026-12-09
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0002_audit_prev_hash_unique"
down_revision: str | None = "0001_baseline"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE audit_log ADD CONSTRAINT uq_audit_log_prev_hash UNIQUE (prev_hash);"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE audit_log DROP CONSTRAINT IF EXISTS uq_audit_log_prev_hash;")
