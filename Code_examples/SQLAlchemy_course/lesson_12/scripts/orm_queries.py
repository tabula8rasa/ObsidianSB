from uuid import uuid4

from bank.db import SessionLocal
from bank.models import Account, Payment
from bank.repo.queries import funded_accounts, has_recent_payment, latest_recent_payment, locked_account, payment_history, total_paid


if __name__ == "__main__":
    with SessionLocal.begin() as session:
        owner = f"ORM {uuid4().hex}"
        account = Account(owner=owner, balance=700)
        session.add(account)
        session.flush()
        session.add(Payment(account_id=account.id, amount=30))
        assert session.get(Account, account.id) is account
        assert has_recent_payment(session, account.id)
        assert latest_recent_payment(session, account.id).amount == 30
        assert locked_account(session, account.id) is account
        print("history:", [item.amount for item in payment_history(session, owner)])
        print("funded:", len(funded_accounts(session, 700)), "paid:", total_paid(session, account.id))
