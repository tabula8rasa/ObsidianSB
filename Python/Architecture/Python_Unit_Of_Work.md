---
title: "Python Unit of Work"
aliases:
  - "Unit of Work"
  - "UoW"
tags:
  - python
  - architecture
  - sqlalchemy
  - transactions
---

# Python Unit of Work

A **Unit of Work** gives one business operation a single transaction boundary. If a transfer debits Alice and then fails to find Bob, the debit must disappear.

SQLAlchemy already tracks changes in a [[SQLAlchemy_Session_Lifecycle|Session]]. An application wrapper makes the commit policy explicit and gives repositories a shared session.

## A rollback-by-default policy

Use the SQLAlchemy 2.0 `accounts.py` example from the session note. Save this file as `transfers.py`. The [[Python_Context_Managers|context manager]] owns the session. The repository only loads accounts.

```python
from accounts import Account, Session, engine

class Accounts:
    def __init__(self, session):
        self.session = session

    def get(self, key):
        account = self.session.get(Account, key)
        if account is None:
            raise LookupError(key)
        return account

class UnitOfWork:
    def __init__(self, factory):
        self.factory = factory

    def __enter__(self):
        self.session = self.factory()
        self.accounts = Accounts(self.session)
        return self

    def commit(self):
        self.session.commit()

    def __exit__(self, exc_type, exc, traceback):
        try:
            self.session.rollback()
        finally:
            self.session.close()

def transfer(uow, source, target, amount):
    if amount <= 0 or source == target:
        raise ValueError("invalid transfer")
    with uow:
        sender = uow.accounts.get(source)
        if sender.balance < amount:
            raise ValueError("insufficient funds")
        sender.balance -= amount
        receiver = uow.accounts.get(target)
        receiver.balance += amount
        uow.commit()
```

`rollback()` ends any pending transaction and does nothing when none is active. Exceptions propagate because `__exit__` returns `None`. Keep `commit()` last. An exception after a successful commit cannot undo that commit.

## Prove that a partial update disappears

Run this in a fresh process beside `transfers.py`.

```python
from accounts import Account, Session, engine
from transfers import UnitOfWork, transfer

with Session(engine) as session, session.begin():
    session.add(Account(id=1, owner="Alice", balance=100))

try:
    transfer(UnitOfWork(lambda: Session(engine)), 1, 2, 30)
except LookupError as error:
    assert error.args == (2,)
else:
    raise AssertionError("missing receiver should abort the transfer")

with Session(engine) as check:
    assert check.get(Account, 1).balance == 100
```

Checking in a fresh session catches accidental early commits. A fake with an empty rollback method cannot prove this property.

## Boundaries

- Add a transfer journal by passing the same session to its repository. Committing inside either repository would split the operation.
- With `AsyncSession`, use [[Python_Async_Context_Managers|async with]], await reads, commit, rollback and close, and give concurrent tasks independent sessions.
- This single-writer demonstration omits concurrency control. For concurrent transfers see [[SQLAlchemy_Transactions|row locking and transaction management]].
- An email or a broker publish cannot be rolled back by the database. An outbox row written in the same transaction can represent pending delivery.

Martin Fowler describes [Unit of Work](https://martinfowler.com/eaaCatalog/unitOfWork.html) in *Patterns of Enterprise Application Architecture*.

[[00_Python_Index|Python index]]
