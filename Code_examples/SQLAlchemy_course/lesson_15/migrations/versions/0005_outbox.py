"""Outbox."""

from alembic import op
import sqlalchemy as sa

revision = "0005"
down_revision = '0004'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "outbox",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("payment_id", sa.Integer, sa.ForeignKey("payments.id", name="fk_outbox_payment_id_payments")),
        sa.Column("message", sa.String(160), nullable=False),
        sa.Column("status", sa.String(16), server_default="pending", nullable=False),
        sa.Column("lease_until", sa.DateTime(timezone=True)),
        sa.Column("lease_token", sa.String(32)),
        sa.CheckConstraint("status IN ('pending', 'processing', 'done')", name=op.f("ck_outbox_status")),
        sa.CheckConstraint(
            "(status = 'processing' AND lease_until IS NOT NULL AND lease_token IS NOT NULL) OR "
            "(status <> 'processing' AND lease_until IS NULL AND lease_token IS NULL)",
            name=op.f("ck_outbox_lease"),
        ),
        sa.UniqueConstraint("payment_id", name="uq_outbox_payment_id"),
    )


def downgrade():
    op.drop_table("outbox")
