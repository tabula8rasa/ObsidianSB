from sqlalchemy import text

from bank.db import engine
from bank.rules import BankError, check_transfer


class DemoRollback(Exception):
    pass


def transfer(from_id: int, to_id: int, amount: int, *, fail: bool = False) -> None:
    check_transfer(from_id, to_id, amount)
    params = {"source": from_id, "target": to_id, "amount": amount}
    with engine.begin() as conn:
        accounts = conn.execute(text(
            "SELECT id, balance FROM accounts WHERE id IN (:source, :target) ORDER BY id FOR UPDATE"
        ), params).all()
        balances = {row.id: row.balance for row in accounts}
        if len(balances) != 2 or balances[from_id] < amount:
            raise BankError("account missing or insufficient funds")
        conn.execute(text("UPDATE accounts SET balance = balance - :amount WHERE id = :source"), params)
        if fail:
            raise DemoRollback
        conn.execute(text("UPDATE accounts SET balance = balance + :amount WHERE id = :target"), params)
        conn.execute(text(
            "INSERT INTO transfers (from_id, to_id, amount) VALUES (:source, :target, :amount)"
        ), params)


def demo_accounts():
    with engine.connect() as conn:
        assert not conn.in_transaction() #транзакция еще не началась - только взято соединение из pool
        ids = conn.execute(text(
            "INSERT INTO accounts (owner, balance) VALUES ('Alice', 1000), ('Bob', 0) RETURNING id"
        )).scalars().all()
        assert conn.in_transaction() #транзакция началась - execute стартовал ее слово begin и текстом запроса
        conn.commit()
    return ids


def balances(first, second):
    with engine.connect() as conn:
        rows = conn.execute(text(
            "SELECT id, balance FROM accounts WHERE id IN (:first, :second)"
        ), {"first": first, "second": second}).all()
        conn.rollback()
    values = dict(row._tuple() for row in rows)
    return values[first], values[second]


if __name__ == "__main__":
    first, second = demo_accounts()
    try:
        transfer(first, second, 250, fail=True)
    except DemoRollback:
        assert balances(first, second) == (1000, 0)
        print("rollback:", balances(first, second))
    transfer(first, second, 250)
    assert balances(first, second) == (750, 250)
    print("commit:", balances(first, second))
