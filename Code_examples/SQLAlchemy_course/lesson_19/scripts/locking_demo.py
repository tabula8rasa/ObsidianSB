from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from sqlalchemy import select, text, update
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm.exc import StaleDataError

from bank.db import SessionLocal, engine
from bank.models import Account
from bank.services.transfer import transfer
from scripts.transactions_demo import create_pair, read_pair


def lost_update(lock):
    account_id, other = create_pair(100)
    ready = Barrier(2, timeout=10)
    account = Account.__table__

    def debit(_):
        with engine.begin() as conn:
            stmt = select(account.c.balance).where(account.c.id == account_id)
            if lock:
                ready.wait()
                balance = conn.scalar(stmt.with_for_update())
            else:
                balance = conn.scalar(stmt)
                ready.wait()
            conn.execute(update(account).where(account.c.id == account_id).values(
                balance=balance - 10, version=account.c.version + 1,
            ))

    with ThreadPoolExecutor(max_workers=2) as threads:
        list(threads.map(debit, range(2)))
    return read_pair(account_id, other)[0]


def deadlock_demo(first, second):
    ready = Barrier(2, timeout=10)

    def take_locks(pair):
        try:
            with SessionLocal.begin() as session:
                session.execute(text("SET LOCAL lock_timeout = '10s'"))
                for index, account_id in enumerate(pair):
                    session.execute(select(Account.id).where(Account.id == account_id).with_for_update())
                    if index == 0:
                        ready.wait()
        except DBAPIError as exc:
            if getattr(exc.orig, "sqlstate", None) != "40P01":
                raise
            return "40P01"
        return "ok"

    with ThreadPoolExecutor(max_workers=2) as threads:
        return sorted(threads.map(take_locks, [(first, second), (second, first)]))


def optimistic_demo(account_id):
    with SessionLocal() as stale:
        account = stale.get(Account, account_id)
        with SessionLocal.begin() as fresh:
            fresh.get(Account, account_id).balance += 1
        account.balance += 2
        try:
            stale.commit()
        except StaleDataError:
            stale.rollback()
        else:
            raise AssertionError("stale version accepted")


def transfer_stress(first, second):
    def round_trip(_):
        transfer(first, second, 1)
        transfer(second, first, 1)

    before = read_pair(first, second)
    with ThreadPoolExecutor(max_workers=8) as threads:
        list(threads.map(round_trip, range(40)))
    assert read_pair(first, second) == before


if __name__ == "__main__":
    first, second = create_pair(100)
    unprotected, protected = lost_update(False), lost_update(True)
    assert (unprotected, protected) == (90, 80)
    print("without / with lock:", unprotected, protected)
    assert deadlock_demo(first, second) == ["40P01", "ok"]
    transfer_stress(first, second)
    optimistic_demo(first)
    for options in ({"nowait": True}, {"skip_locked": True}, {"key_share": True, "read": True}):
        print(select(Account.id).with_for_update(**options).compile(engine))
