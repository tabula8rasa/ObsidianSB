"""Users."""

from alembic import op
import sqlalchemy as sa

revision = "0003"
down_revision = '0002'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("users", sa.Column("id", sa.Integer, primary_key=True), sa.Column("name", sa.String(100), nullable=False))
    op.add_column("accounts", sa.Column("user_id", sa.Integer))
    op.create_foreign_key("fk_accounts_user_id_users", "accounts", "users", ["user_id"], ["id"])
    op.create_index("ix_accounts_user_id", "accounts", ["user_id"])


def downgrade():
    op.drop_index("ix_accounts_user_id", table_name="accounts")
    op.drop_constraint("fk_accounts_user_id_users", "accounts", type_="foreignkey")
    op.drop_column("accounts", "user_id")
    op.drop_table("users")
