"""Add a currency column and support inserts from the previous application."""
from alembic import op
import sqlalchemy as sa

revision = "0003_currency"
down_revision = "0002"


def upgrade():
    op.add_column("accounts", sa.Column("currency", sa.String(3)))
    op.alter_column("accounts", "currency", server_default="RUB")


def downgrade():
    op.drop_column("accounts", "currency")
