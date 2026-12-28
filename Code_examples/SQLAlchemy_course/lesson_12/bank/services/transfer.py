from time import sleep

from sqlalchemy import select
from sqlalchemy.exc import DBAPIError

from bank.db import SessionLocal
from bank.models import Account, Transfer
from bank.rules import BankError, check_transfer


def transfer(from_id: int, to_id: int, amount: int) -> int:
    check_transfer(from_id, to_id, amount)
    for attempt in range(3):
        try:
            return _transfer_once(from_id, to_id, amount)
        except DBAPIError as exc:
            if getattr(exc.orig, "sqlstate", None) != "40P01" or attempt == 2:
                raise
            sleep(0.01 * (attempt + 1))


def _transfer_once(from_id, to_id, amount):
    with SessionLocal.begin() as session:
        rows = session.scalars(
            select(Account).where(Account.id.in_([from_id, to_id])).order_by(Account.id).with_for_update()
        ).all()
        accounts = {account.id: account for account in rows}
        if len(accounts) != 2 or accounts[from_id].balance < amount:
            raise BankError("account missing or insufficient funds")
        accounts[from_id].balance -= amount
        accounts[to_id].balance += amount
        record = Transfer(from_id=from_id, to_id=to_id, amount=amount)
        session.add(record)
        session.flush()
        return record.id
