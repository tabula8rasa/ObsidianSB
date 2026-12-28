import asyncio

from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from bank.async_db import AsyncSessionLocal, async_engine
from bank.models import Account, Payment, User
from bank.services.async_operations import pay, transfer


async def main():
    try:
        async with AsyncSessionLocal.begin() as session:
            debit, credit = Account(owner="Async Alice", balance=1000), Account(owner="Async Bob", balance=0)
            user = User(name="Async Alice", accounts=[debit])
            session.add_all([user, credit])
            await session.flush()
            source, target, user_id = debit.id, credit.id, user.id
            payees = [Account(owner=f"Payee {i}", balance=20) for i in range(25)]
            session.add_all(payees)
            await session.flush()
            payee_ids = [account.id for account in payees]

        results = await asyncio.gather(
            *(transfer(source, target, 2) for _ in range(25)),
            *(pay(account_id, 5) for account_id in payee_ids),
        )
        assert len(results) == 50
        async with AsyncSessionLocal() as session:
            account = await session.get(Account, target)
            assert account.balance == 50
            owner = await session.scalar(select(User).where(User.id == user_id).options(selectinload(User.accounts)))
            assert owner.accounts[0].balance == 950
            payment_count = await session.scalar(select(func.count()).select_from(Payment).where(
                Payment.account_id.in_(payee_ids)
            ))
            assert payment_count == 25
        print("25 transfers, 25 payments")
    finally:
        await async_engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
