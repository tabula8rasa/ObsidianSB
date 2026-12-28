import pytest
from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from bank.db import SessionLocal, engine
from bank.models import Account, Outbox, Payment, Transfer
from scripts.transactions_demo import create_pair


def pytest_collection_modifyitems(items):
    if engine.url.database != "bank_test" and any("test_transactions.py" in str(item.path) for item in items):
        raise pytest.UsageError("Use make test to run integration tests on bank_test")


@pytest.fixture
def db_session():
    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            with Session(connection, join_transaction_mode="create_savepoint") as session:
                yield session
        finally:
            transaction.rollback()


@pytest.fixture
def committed_pair():
    ids = tuple(create_pair(1000))
    yield ids
    with SessionLocal.begin() as session:
        payments = select(Payment.id).where(Payment.account_id.in_(ids))
        session.execute(delete(Outbox).where(Outbox.payment_id.in_(payments)))
        session.execute(delete(Payment).where(Payment.account_id.in_(ids)))
        session.execute(delete(Transfer).where(or_(Transfer.from_id.in_(ids), Transfer.to_id.in_(ids))))
        session.execute(delete(Account).where(Account.id.in_(ids)))
