"""Initial schema."""

from alembic import op


revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        CREATE TABLE accounts (
            id SERIAL PRIMARY KEY,
            owner VARCHAR(100) NOT NULL,
            balance BIGINT DEFAULT 0 NOT NULL,
            CONSTRAINT ck_accounts_balance CHECK (balance >= 0)
        )
    """)
    op.execute("""
        CREATE TABLE payments (
            id SERIAL PRIMARY KEY,
            account_id INTEGER NOT NULL CONSTRAINT fk_payments_account_id_accounts REFERENCES accounts(id),
            amount BIGINT NOT NULL,
            reference VARCHAR(64),
            created_at TIMESTAMPTZ DEFAULT now() NOT NULL,
            CONSTRAINT ck_payments_amount CHECK (amount > 0),
            CONSTRAINT uq_payments_reference UNIQUE (reference)
        )
    """)
    op.execute("""
        CREATE TABLE transfers (
            id SERIAL PRIMARY KEY,
            from_id INTEGER NOT NULL CONSTRAINT fk_transfers_from_id_accounts REFERENCES accounts(id),
            to_id INTEGER NOT NULL CONSTRAINT fk_transfers_to_id_accounts REFERENCES accounts(id),
            amount BIGINT NOT NULL,
            CONSTRAINT ck_transfers_amount CHECK (amount > 0),
            CONSTRAINT ck_transfers_distinct_accounts CHECK (from_id <> to_id)
        )
    """)
    op.execute("""CREATE INDEX ix_payments_account_id ON payments (account_id)""")


def downgrade():
    op.drop_table("transfers")
    op.drop_table("payments")
    op.drop_table("accounts")
