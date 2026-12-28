from datetime import timedelta

from sqlalchemy import func, select

from bank.models import Account, Payment


def payment_history(session, owner, *, limit=20, offset=0):
    return session.scalars(
        select(Payment).join(Account, Payment.account_id == Account.id)
        .where(Account.owner == owner)
        .order_by(Payment.created_at.desc(), Payment.id.desc()).limit(limit).offset(offset)
    ).all()


def funded_accounts(session, minimum):
    return session.scalars(
        select(Account).where(Account.balance >= minimum).order_by(Account.balance.desc(), Account.id)
    ).all()


def total_paid(session, account_id):
    return session.execute(select(func.coalesce(func.sum(Payment.amount), 0)).where(
        Payment.account_id == account_id
    )).scalar_one()


def recent_payment_query(account_id, at):
    return select(Payment.id).where(
        Payment.account_id == account_id,
        Payment.created_at > at - timedelta(seconds=60),
    )


def has_recent_payment(session, account_id):
    at = session.scalar(select(func.clock_timestamp()))
    return session.scalar(select(recent_payment_query(account_id, at).exists()))


def latest_recent_payment(session, account_id):
    at = session.scalar(select(func.clock_timestamp()))
    return session.scalar(select(Payment).where(Payment.id.in_(
        recent_payment_query(account_id, at)
    )).order_by(Payment.created_at.desc(), Payment.id.desc()).limit(1))


def locked_account(session, account_id):
    return session.scalar(select(Account).where(Account.id == account_id).with_for_update())
