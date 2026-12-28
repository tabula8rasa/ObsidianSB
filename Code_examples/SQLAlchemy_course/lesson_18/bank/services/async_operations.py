import asyncio

from sqlalchemy.exc import DBAPIError

from bank.async_db import AsyncSessionLocal
from bank.repo.repositories import AccountRepository, PaymentRepository, TransferRepository
from bank.rules import check_amount, check_transfer
from bank.services.pay import pay_in
from bank.services.transfer import transfer_in


async def transfer(from_id: int, to_id: int, amount: int) -> int:
    check_transfer(from_id, to_id, amount)

    def apply(session):
        return transfer_in(AccountRepository(session), TransferRepository(session), from_id, to_id, amount)

    for attempt in range(3):
        try:
            async with AsyncSessionLocal.begin() as session:
                return await session.run_sync(apply)
        except DBAPIError as exc:
            if getattr(exc.orig, "sqlstate", None) != "40P01" or attempt == 2:
                raise
            await asyncio.sleep(0.01 * (attempt + 1))


async def pay(account_id: int, amount: int) -> int:
    check_amount(amount)

    def apply(session):
        return pay_in(AccountRepository(session), PaymentRepository(session), account_id, amount)

    async with AsyncSessionLocal.begin() as session:
        return await session.run_sync(apply)
