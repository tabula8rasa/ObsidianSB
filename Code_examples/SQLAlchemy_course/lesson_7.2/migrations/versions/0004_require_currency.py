"""Enforce the currency invariant after the backfill."""
from alembic import op

revision = "0004_currency"
down_revision = "0003_currency"


def upgrade():
    # Covers small databases and any rows missed by the optional batch backfill.
    op.execute("UPDATE accounts SET currency = 'RUB' WHERE currency IS NULL")
    op.alter_column("accounts", "currency", nullable=False)


def downgrade():
    op.alter_column("accounts", "currency", nullable=True)
