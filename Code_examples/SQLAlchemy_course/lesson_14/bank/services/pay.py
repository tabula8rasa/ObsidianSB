from sqlalchemy import func, select, text

from bank.db import SessionLocal
from bank.models import Outbox, Payment, PaymentStatus
from bank.repo.queries import locked_account, recent_payment_query
from bank.rules import BankError, check_amount

PAYMENT_NAMESPACE = 2401


class PaymentTooSoon(BankError):
    pass


def pay(account_id: int, amount: int) -> int:
    check_amount(amount)
    with SessionLocal.begin() as session:
        session.execute(text("SELECT pg_advisory_xact_lock(:namespace, :account)"), {
            "namespace": PAYMENT_NAMESPACE, "account": account_id,
        })
        account = locked_account(session, account_id)
        now = session.scalar(select(func.clock_timestamp()))
        if session.scalar(select(recent_payment_query(account_id, now).exists())):
            raise PaymentTooSoon("only one payment per account per 60 seconds")

        if account is None or account.balance < amount:
            raise BankError("account missing or insufficient funds")

        account.balance -= amount
        payment = Payment(account_id=account_id, amount=amount, created_at=now, status=PaymentStatus.posted)
        session.add(payment)
        session.flush()
        session.add(Outbox(payment_id=payment.id, message=f"payment.posted:{payment.id}"))
        return payment.id
