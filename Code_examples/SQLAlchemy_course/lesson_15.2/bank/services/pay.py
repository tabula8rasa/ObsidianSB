from bank.repo.uow import UnitOfWork
from bank.rules import BankError, check_amount

PAYMENT_NAMESPACE = 2401


class PaymentTooSoon(BankError):
    pass


def pay(account_id: int, amount: int, *, request_key: str | None = None, uow_factory=UnitOfWork) -> int:
    check_amount(amount)
    with uow_factory() as uow:
        def execute():
            return pay_in(uow.accounts, uow.payments, account_id, amount)
        
        if request_key is None:
            return execute()
        return uow.requests.execute_once(request_key, f"pay:{account_id}:{amount}", execute)


def pay_in(accounts, payments, account_id, amount):
    payments.lock_window(PAYMENT_NAMESPACE, account_id)
    account = accounts.lock(account_id).get(account_id)
    now = payments.now()
    if payments.has_recent(account_id, now):
        raise PaymentTooSoon("only one payment per account per 60 seconds")

    if account is None or account.balance < amount:
        raise BankError("account missing or insufficient funds")
    account.balance -= amount
    return payments.add(account_id, amount, now)
