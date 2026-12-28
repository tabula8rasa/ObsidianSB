from sqlalchemy import inspect

from bank.db import SessionLocal
from bank.models import Account


def show(session, account):
    state = inspect(account)
    status = next(name for name in ("transient", "pending", "persistent", "detached") if getattr(state, name))
    print(status, "new:", len(session.new), "dirty:", len(session.dirty), "expired:", state.expired)


if __name__ == "__main__":
    with SessionLocal() as session:
        account = Account(owner="Unit of Work", balance=500)
        show(session, account)
        session.add(account)
        show(session, account)
        session.flush()
        show(session, account)
        assert session.get(Account, account.id) is account
        account.balance += 25
        show(session, account)
        session.commit()
        assert inspect(account).expired
        show(session, account)
        print(account.balance)
    show(session, account)
    assert inspect(account).detached
