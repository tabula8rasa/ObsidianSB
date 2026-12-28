"""Account version."""

from alembic import op
import sqlalchemy as sa

revision = "0004"
down_revision = '0003'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("accounts", sa.Column("version", sa.Integer, server_default="1", nullable=False))


def downgrade():
    op.drop_column("accounts", "version")
