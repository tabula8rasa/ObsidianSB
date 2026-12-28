from sqlalchemy import func, select, text

from bank.models import Account, Outbox, Payment, PaymentStatus, Transfer
from bank.repo.queries import recent_payment_query


class AccountRepository:
    def __init__(self, session):
        self.session = session

    def lock(self, *ids):
        rows = self.session.scalars(
            select(Account).where(Account.id.in_(ids)).order_by(Account.id).with_for_update()
        ).all()
        return {row.id: row for row in rows}


class TransferRepository:
    def __init__(self, session):
        self.session = session

    def add(self, from_id, to_id, amount):
        record = Transfer(from_id=from_id, to_id=to_id, amount=amount)
        self.session.add(record)
        self.session.flush()
        return record.id


class PaymentRepository:
    def __init__(self, session):
        self.session = session

    def lock_window(self, namespace, account_id):
        self.session.execute(text("SELECT pg_advisory_xact_lock(:namespace, :account)"), {
            "namespace": namespace, "account": account_id,
        })

    def now(self):
        return self.session.scalar(select(func.clock_timestamp()))

    def has_recent(self, account_id, at):
        return self.session.scalar(select(recent_payment_query(account_id, at).exists()))

    def add(self, account_id, amount, at):
        payment = Payment(account_id=account_id, amount=amount, created_at=at, status=PaymentStatus.posted)
        self.session.add(payment)
        self.session.flush()
        self.session.add(Outbox(payment_id=payment.id, message=f"payment.posted:{payment.id}"))
        return payment.id
