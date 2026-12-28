from sqlalchemy import func, select

from bank.db import SessionLocal
from bank.models import Account, Outbox, Payment
from scripts.advisory_demo import payment_race
from scripts.locking_demo import deadlock_demo, transfer_stress
from scripts.transactions_demo import read_pair


def test_commit_with_external_transaction(db_session):
    account = Account(owner="Rolled back", balance=5)
    db_session.add(account)
    db_session.flush()
    account_id = account.id
    db_session.commit()
    assert db_session.get(Account, account_id) is not None
    with SessionLocal() as observer:
        assert observer.get(Account, account_id) is None


def test_concurrent_payments(committed_pair):
    account_id, other_id = committed_pair
    assert payment_race(account_id) == ["paid", "rate limited"]
    assert read_pair(account_id, other_id) == (990, 0)
    with SessionLocal() as session:
        assert session.scalar(select(func.count()).select_from(Payment).where(Payment.account_id == account_id)) == 1
        assert session.scalar(select(func.count()).select_from(Outbox).join(Payment).where(
            Payment.account_id == account_id
        )) == 1


def test_deadlock_and_ordered_transfer(committed_pair):
    assert deadlock_demo(*committed_pair) == ["40P01", "ok"]
    transfer_stress(*committed_pair)
