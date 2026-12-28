from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

from sqlalchemy import create_engine, text

from bank.db import url
from bank.services.pay import PaymentTooSoon, pay
from scripts.transactions_demo import create_pair, read_pair


def payment_race(account_id):
    ready = Barrier(2, timeout=10)

    def attempt(_):
        ready.wait()
        try:
            pay(account_id, 10)
        except PaymentTooSoon:
            return "rate limited"
        return "paid"

    with ThreadPoolExecutor(max_workers=2) as threads:
        return sorted(threads.map(attempt, range(2)))


def session_lock_demo():
    pooled = create_engine(url, pool_size=1, max_overflow=0)
    observer = create_engine(url)
    key = {"key": uuid4().int >> 65}
    try:
        with pooled.connect() as conn:
            pid = conn.scalar(text("SELECT pg_backend_pid()"))
            conn.execute(text("SELECT pg_advisory_lock(:key)"), key)
        try:
            with observer.connect() as conn:
                result = conn.scalar(text("SELECT pg_try_advisory_xact_lock(:key)"), key)
                assert result is False
        finally:
            with pooled.connect() as conn:
                assert pid == conn.scalar(text("SELECT pg_backend_pid()"))
                assert conn.scalar(text("SELECT pg_advisory_unlock(:key)"), key)
        print("session lock stayed on pooled backend:", pid)
    finally:
        pooled.dispose()
        observer.dispose()


if __name__ == "__main__":
    account_id, other = create_pair(100)
    result = payment_race(account_id)
    print(result)
    assert result == ["paid", "rate limited"]
    assert read_pair(account_id, other) == (90, 0)
    session_lock_demo()
