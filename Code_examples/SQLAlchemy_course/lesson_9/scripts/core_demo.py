from uuid import uuid4

from sqlalchemy import insert, select

from bank.db import engine
from bank.queries_core import add_payment_example, delete_payment_example, payment_totals, transfer
from bank.models import Account

accounts = Account.__table__


if __name__ == "__main__":
    with engine.begin() as conn:
        first, second = conn.scalars(insert(accounts).returning(accounts.c.id), [
            {"owner": "Core Alice", "balance": 1000},
            {"owner": "Core Bob", "balance": 0},
        ]).all()
    transfer(first, second, 200)
    with engine.begin() as conn:
        balances = conn.scalars(select(accounts.c.balance).where(
            accounts.c.id.in_([first, second])
        ).order_by(accounts.c.id)).all()
        assert balances == [800, 200]
        reference = uuid4().hex
        payment_id = add_payment_example(conn, first, 25, reference)
        assert payment_id is not None
        assert add_payment_example(conn, first, 25, reference) is None
        print(conn.execute(payment_totals()).all())
        delete_payment_example(conn, payment_id)
