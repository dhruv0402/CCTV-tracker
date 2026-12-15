"""Enforce NOT NULL on audit_log.prev_hash so genesis row cannot fork.

Revision ID: 0003_audit_prev_hash_not_null
Revises: 0002_audit_prev_hash_unique
Create Date: 2026-12-09
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0003_audit_prev_hash_not_null"
down_revision: str | None = "0002_audit_prev_hash_unique"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        "UPDATE audit_log SET prev_hash = decode(repeat('00', 32), 'hex') WHERE prev_hash IS NULL;"
    )
    op.execute("ALTER TABLE audit_log ALTER COLUMN prev_hash SET NOT NULL;")


def downgrade() -> None:
    op.execute("ALTER TABLE audit_log ALTER COLUMN prev_hash DROP NOT NULL;")
