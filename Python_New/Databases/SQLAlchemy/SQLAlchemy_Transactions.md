---
title: "SQLAlchemy Transactions"
aliases:
  - "Flush vs Commit"
  - "SQLAlchemy Rollback"
tags:
  - python
  - sqlalchemy
  - transactions
  - postgresql
---

# SQLAlchemy Transactions

A **flush** sends pending changes to the database inside the transaction. A **commit** flushes and finalizes the transaction. A **rollback** abandons the uncommitted changes.

## See an update disappear

Use `accounts.py` from [[SQLAlchemy_Session_Lifecycle|SQLAlchemy Session]]. Run this in a second file in the same directory.

```python
from accounts import Account, Session, engine

engine.echo = True
with Session(engine) as session:
    account = Account(owner="Session experiment", balance=1000)
    session.add(account)
    session.flush()
    account_id = account.id
    account.balance = 1500
    assert account in session.dirty
    session.flush()
    session.rollback()

with Session(engine) as session:
    assert session.get(Account, account_id) is None
```

The log contains the following operations in order. SQL formatting varies by driver.

```text
BEGIN → INSERT → UPDATE → ROLLBACK
BEGIN → SELECT → ROLLBACK
```

An allocated ID proves the insert ran. It does not prove the row survived. PostgreSQL sequences can advance even if the transaction rolls back.

## Put the transaction around the whole operation

```python
from sqlalchemy.orm import sessionmaker
from accounts import Account, engine

SessionFactory = sessionmaker(engine)
with SessionFactory.begin() as session:
    session.add(Account(owner="Alice", balance=1000))
```

Normal exit commits. An exception escaping the block triggers rollback. The factory context also closes the session. Use `with Session(engine) as session:` followed by `with session.begin():` when the session should outlive the transaction.

- **Autoflush** can send changes before an ORM query. Use `with session.no_autoflush:` briefly while constructing incomplete objects. A commit still flushes.
- **Failed flush** leaves a manually managed session needing `session.rollback()` before reuse. With `begin()`, let the exception leave the block.
- **Autobegin** can start a transaction on the first read. Check `session.in_transaction()` if an explicit `begin()` reports an existing transaction.

## When two transfers race

The identity map belongs to one session. In PostgreSQL at Read Committed, two workers can otherwise read the same balance. In a fresh transaction, lock both accounts in a consistent order before validating funds. This function assumes the mapped `Account` and `SessionFactory` above are configured for PostgreSQL.

```python
from sqlalchemy import select

def transfer(source, target, amount):
    if source == target or amount <= 0:
        raise ValueError("invalid transfer")
    with SessionFactory.begin() as session:
        stmt = (select(Account)
                .where(Account.id.in_([source, target]))
                .order_by(Account.id)
                .with_for_update())
        rows = {a.id: a for a in session.scalars(stmt)}
        if len(rows) != 2 or rows[source].balance < amount:
            raise ValueError("missing account or insufficient funds")
        rows[source].balance -= amount
        rows[target].balance += amount
```

A stable lock order reduces deadlock risk. Keep transactions short, record the transfer in the same transaction if needed, and define how retries avoid duplicate transfers. SQLite cannot demonstrate PostgreSQL row locking.

See [[SQL_Transaction_Isolation|Transaction isolation]], [[Python_Unit_Of_Work|Unit of Work]], [SQLAlchemy transaction management](https://docs.sqlalchemy.org/en/20/orm/session_transaction.html) and [PostgreSQL explicit locking](https://www.postgresql.org/docs/16/explicit-locking.html).

[[00_Python_Index|Python index]]
