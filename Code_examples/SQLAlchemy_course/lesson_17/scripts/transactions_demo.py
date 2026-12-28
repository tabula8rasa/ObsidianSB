from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from bank.db import SessionLocal, engine
from bank.models import Account
from bank.rules import BankError
from bank.services.transfer import transfer


def create_pair(balance=1000):
    with SessionLocal.begin() as session:
        first = Account(owner="Alice", balance=balance)
        second = Account(owner="Bob", balance=0)
        session.add_all([first, second])
        session.flush()
        return first.id, second.id


def read_pair(first, second):
    with SessionLocal() as session:
        return session.get(Account, first).balance, session.get(Account, second).balance


if __name__ == "__main__":
    first, second = create_pair()
    assert transfer(first, second, 100) > 0
    assert read_pair(first, second) == (900, 100)
    try:
        transfer(first, second, 901)
    except BankError:
        assert read_pair(first, second) == (900, 100)
    else:
        raise AssertionError("overspending must fail")

    with SessionLocal.begin() as session:
        account = Account(owner="Survives savepoint", balance=10)
        session.add(account)
        try:
            with session.begin_nested():
                session.add(Account(owner="Rejected", balance=-1))
                session.flush()
        except IntegrityError as exc:
            assert exc.orig.sqlstate == "23514"
        saved_id = account.id
    with SessionLocal() as session:
        assert session.get(Account, saved_id).balance == 10
        print("savepoint preserved account:", saved_id)

    with engine.connect().execution_options(isolation_level="REPEATABLE READ") as conn:
        print(conn.scalar(text("SHOW transaction_isolation")))
