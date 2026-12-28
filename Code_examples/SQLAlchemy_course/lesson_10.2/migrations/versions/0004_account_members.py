"""Membership of shared accounts."""
from alembic import op
import sqlalchemy as sa

revision = "0004_members"
down_revision = "0003"


def upgrade():
    op.create_table(
        "account_members",
        sa.Column("account_id", sa.Integer, sa.ForeignKey("accounts.id"), primary_key=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id"), primary_key=True),
        sa.Column("role", sa.String(32), nullable=False),
    )


def downgrade():
    op.drop_table("account_members")
