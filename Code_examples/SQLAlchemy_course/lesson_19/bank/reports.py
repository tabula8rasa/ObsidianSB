from sqlalchemy import func, select

from bank.models import Payment


def payment_report(account_id, *, channel=None, tag=None):
    filtered = select(Payment.id, Payment.account_id, Payment.created_at, Payment.amount).where(
        Payment.account_id == account_id
    )
    if channel is not None:
        filtered = filtered.where(Payment.details["channel"].as_string() == channel)
    if tag is not None:
        filtered = filtered.where(Payment.tags.contains([tag]))
    payments = filtered.cte("filtered_payments")
    timeline = (payments.c.created_at, payments.c.id)
    return select(
        payments.c.id, payments.c.created_at, payments.c.amount,
        func.sum(payments.c.amount).over(
            partition_by=payments.c.account_id, order_by=timeline, rows=(None, 0)
        ).label("running_total"),
    ).order_by(*timeline)
