from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

from sqlalchemy import func, select

from bank.db import SessionLocal
from bank.models import Account, Outbox, Payment, Transfer
from bank.repo.requests import RequestConflict
from bank.services.pay import pay
from bank.services.transfer import transfer


def twice(operation):
    start = Barrier(2)

    def run(_):
        start.wait()
        return operation()

    with ThreadPoolExecutor(max_workers=2) as workers:
        first, second = workers.map(run, range(2))
    assert first == second
    return first


def demo():
    with SessionLocal.begin() as session:
        source, target = Account(owner="Sender", balance=200), Account(owner="Recipient")
        session.add_all([source, target])
        session.flush()
        sender, recipient = source.id, target.id
    transfer_key, pay_key = uuid4().hex, uuid4().hex
    transfer_id = twice(lambda: transfer(sender, recipient, 100, request_key=transfer_key))
    payment_id = twice(lambda: pay(recipient, 30, request_key=pay_key))
    try:
        pay(recipient, 31, request_key=pay_key)
    except RequestConflict:
        pass
    else:
        raise AssertionError("expected a conflict for a different amount")
    with SessionLocal() as session:
        assert session.get(Account, sender).balance == 100
        assert session.get(Account, recipient).balance == 70
        for model, condition in (
            (Transfer, Transfer.from_id == sender),
            (Payment, Payment.account_id == recipient),
            (Outbox, Outbox.payment_id == payment_id),
        ):
            assert session.scalar(select(func.count()).select_from(model).where(condition)) == 1
    print(f"Один перевод {transfer_id}, один платёж {payment_id}, остатки 100 и 70")


if __name__ == "__main__":
    demo()
