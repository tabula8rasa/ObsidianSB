from sqlalchemy import (
    BigInteger, CheckConstraint, Column, DateTime, ForeignKey, Integer,
    MetaData, String, Table, UniqueConstraint, func,
)

metadata = MetaData(naming_convention={
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
})

accounts = Table(
    "accounts", metadata,
    Column("id", Integer, primary_key=True),
    Column("owner", String(100), nullable=False),
    Column("balance", BigInteger, server_default="0", nullable=False),
    CheckConstraint("balance >= 0", name="balance"),
)
payments = Table(
    "payments", metadata,
    Column("id", Integer, primary_key=True),
    Column("account_id", ForeignKey("accounts.id"), nullable=False, index=True),
    Column("amount", BigInteger, nullable=False),
    Column("reference", String(64)),
    Column("created_at", DateTime(timezone=True), server_default=func.now(), nullable=False),
    CheckConstraint("amount > 0", name="amount"),
    UniqueConstraint("reference"),
)
transfers = Table(
    "transfers", metadata,
    Column("id", Integer, primary_key=True),
    Column("from_id", ForeignKey("accounts.id"), nullable=False),
    Column("to_id", ForeignKey("accounts.id"), nullable=False),
    Column("amount", BigInteger, nullable=False),
    CheckConstraint("amount > 0", name="amount"),
    CheckConstraint("from_id <> to_id", name="distinct_accounts"),
)
