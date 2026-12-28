from sqlalchemy import delete, func, insert, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert

from bank.db import engine
from bank.rules import BankError, check_transfer
from bank.models import Account, Payment, Transfer

accounts = Account.__table__
payments = Payment.__table__
transfers = Transfer.__table__


def transfer(from_id: int, to_id: int, amount: int) -> None:
    check_transfer(from_id, to_id, amount)
    with engine.begin() as conn:
        balances = dict(conn.execute(
            select(accounts.c.id, accounts.c.balance)
            .where(accounts.c.id.in_([from_id, to_id])).order_by(accounts.c.id)
            .with_for_update()
        ).tuples().all())
        if len(balances) != 2 or balances[from_id] < amount:
            raise BankError("account missing or insufficient funds")
        for account_id, delta in ((from_id, -amount), (to_id, amount)):
            conn.execute(update(accounts).where(accounts.c.id == account_id).values(
                balance=accounts.c.balance + delta, version=accounts.c.version + 1
            ))
        conn.execute(insert(transfers).values(from_id=from_id, to_id=to_id, amount=amount))


def add_payment_example(conn, account_id, amount, reference):
    return conn.scalar(
        pg_insert(payments).values(account_id=account_id, amount=amount, reference=reference)
        .on_conflict_do_nothing(index_elements=[payments.c.reference])
        .returning(payments.c.id)
    )


def payment_totals():
    return (
        select(accounts.c.owner, func.sum(payments.c.amount).label("total"))
        .join(payments).group_by(accounts.c.owner).order_by(accounts.c.owner)
    )


def delete_payment_example(conn, payment_id):
    conn.execute(delete(payments).where(payments.c.id == payment_id))
