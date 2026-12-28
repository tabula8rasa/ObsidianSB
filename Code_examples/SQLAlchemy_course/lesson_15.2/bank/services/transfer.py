from time import sleep

from bank.repo.uow import Deadlock, UnitOfWork
from bank.rules import BankError, check_transfer


def transfer(from_id: int, to_id: int, amount: int, *, request_key: str | None = None, uow_factory=UnitOfWork) -> int:
    check_transfer(from_id, to_id, amount)
    for attempt in range(3):
        try:
            with uow_factory() as uow:
                def execute():
                    return transfer_in(uow.accounts, uow.transfers, from_id, to_id, amount)
                
                if request_key is None:
                    return execute()
                return uow.requests.execute_once(request_key, f"transfer:{from_id}:{to_id}:{amount}", execute)
        except Deadlock:
            if attempt == 2:
                raise
            sleep(0.01 * (attempt + 1))


def transfer_in(accounts, transfers, from_id, to_id, amount):
    rows = accounts.lock(from_id, to_id)
    if len(rows) != 2 or rows[from_id].balance < amount:
        raise BankError("account missing or insufficient funds")
    rows[from_id].balance -= amount
    rows[to_id].balance += amount
    return transfers.add(from_id, to_id, amount)
