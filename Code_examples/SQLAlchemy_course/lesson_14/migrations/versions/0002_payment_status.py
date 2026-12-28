"""Payment status."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

payment_status = postgresql.ENUM("pending", "posted", name="paymentstatus", create_type=False)

revision = "0002"
down_revision = '0001'
branch_labels = None
depends_on = None


def upgrade():
    payment_status.create(op.get_bind())
    op.add_column("payments", sa.Column("status", payment_status, server_default="pending", nullable=False))
    op.create_index("ix_payments_status", "payments", ["status"])


def downgrade():
    op.drop_index("ix_payments_status", table_name="payments")
    op.drop_column("payments", "status")
    payment_status.drop(op.get_bind())
