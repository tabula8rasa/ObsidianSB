"""Persist the request and its result in the business transaction."""
from alembic import op
import sqlalchemy as sa

revision = "0006_requests"
down_revision = "0005"


def upgrade():
    op.create_table(
        "operation_requests",
        sa.Column("key", sa.String(128), primary_key=True),
        sa.Column("signature", sa.String(160), nullable=False),
        sa.Column("result_id", sa.Integer),
    )


def downgrade():
    op.drop_table("operation_requests")
