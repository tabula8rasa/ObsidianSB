from sqlalchemy import text

from bank.db import engine

DDL = (
    """
    CREATE TABLE accounts (
        id SERIAL PRIMARY KEY,
        owner VARCHAR(100) NOT NULL,
        balance BIGINT DEFAULT 0 NOT NULL,
        CONSTRAINT ck_accounts_balance CHECK (balance >= 0)
    )
    """,
    """
    CREATE TABLE transfers (
        id SERIAL PRIMARY KEY,
        from_id INTEGER NOT NULL CONSTRAINT fk_transfers_from_id_accounts REFERENCES accounts(id),
        to_id INTEGER NOT NULL CONSTRAINT fk_transfers_to_id_accounts REFERENCES accounts(id),
        amount BIGINT NOT NULL,
        CONSTRAINT ck_transfers_amount CHECK (amount > 0),
        CONSTRAINT ck_transfers_distinct_accounts CHECK (from_id <> to_id)
    )
    """,
)


if __name__ == "__main__":
    with engine.begin() as conn:
        for statement in DDL:
            conn.execute(text(statement.replace("CREATE TABLE ", "CREATE TABLE IF NOT EXISTS ", 1)))
