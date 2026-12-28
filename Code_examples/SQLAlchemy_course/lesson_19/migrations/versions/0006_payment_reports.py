"""Payment reports."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0006"
down_revision = '0005'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("payments", sa.Column(
        "details", postgresql.JSONB, server_default=sa.text("'{}'::jsonb"), nullable=False,
    ))
    op.add_column("payments", sa.Column(
        "tags", postgresql.ARRAY(sa.String(32)), server_default=sa.text("ARRAY[]::varchar[]"), nullable=False,
    ))
    op.create_index("ix_payments_account_time", "payments", ["account_id", "created_at", "id"])
    op.create_index(
        "ix_payments_pending_time", "payments", ["created_at"], postgresql_where=sa.text("status = 'pending'"),
    )


def downgrade():
    op.drop_index("ix_payments_pending_time", table_name="payments")
    op.drop_index("ix_payments_account_time", table_name="payments")
    op.drop_column("payments", "tags")
    op.drop_column("payments", "details")
