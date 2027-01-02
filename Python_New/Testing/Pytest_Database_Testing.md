---
title: "Pytest Database Testing"
aliases:
  - "SQLAlchemy Test Isolation"
  - "PostgreSQL Test Fixtures"
tags:
  - python
  - testing
  - pytest
  - sqlalchemy
  - postgresql
---

# Pytest Database Testing

For PostgreSQL integration tests, start an **outer transaction** on a dedicated connection. Bind a SQLAlchemy 2.0 session to it with `join_transaction_mode="create_savepoint"`. The application can commit a savepoint while the fixture keeps control of the outer transaction.

> [!warning] Test database only
> Supply an `engine` fixture pointing to a disposable PostgreSQL database with the test schema already applied. Never reuse production credentials. A rollback cannot undo every side effect.

## 1. Own the connection in the fixture

Put the fixture in `tests/conftest.py`. A session-scoped engine can come from Testcontainers with a Docker-compatible runtime. Use a separate schema or database for each parallel worker.

```python
import pytest
from sqlalchemy.orm import Session

@pytest.fixture
def db_session(engine):
    with engine.connect() as conn:
        outer = conn.begin()
        try:
            with Session(bind=conn, join_transaction_mode="create_savepoint") as session:
                yield session
        finally:
            outer.rollback()
```

## 2. Exercise an internal commit

Assume a fresh `accounts` table with the mapping from [[SQLAlchemy_Session_Lifecycle|SQLAlchemy Session]] and a registered `integration` marker. The imported class supplies the mapping. The fixture supplies the PostgreSQL connection.

```python
import pytest
from sqlalchemy import select
from accounts import Account

@pytest.mark.integration
@pytest.mark.parametrize("attempt", [1, 2])
def test_account_commit(db_session, attempt):
    query = select(Account).where(Account.owner == "fixture-probe")
    assert db_session.scalars(query).all() == []
    db_session.add(Account(owner="fixture-probe", balance=attempt))
    db_session.commit()
    assert db_session.scalars(query).one().balance == attempt
```

Run both cases sequentially against the same test database. Each should start empty and see its own row after commit. A leaked write makes the second case fail at the first assertion.

## 3. Know when to change the test

- Inject this same session into the application. Commits on independent connections escape the outer transaction.
- Sequence values can advance. Check generated IDs for presence and relationships instead of assuming `id == 1`.
- Network calls, files and published events need independent cleanup or [[Pytest_Mocking|test doubles]].
- For visibility across connections, real commits or concurrent locks, use a disposable schema, independent transactions and explicit cleanup. An inner savepoint cannot demonstrate cross-connection visibility.

See [[SQLAlchemy_Transactions|transaction boundaries]] and [SQLAlchemy's external transaction recipe](https://docs.sqlalchemy.org/en/20/orm/session_transaction.html#joining-a-session-into-an-external-transaction-such-as-for-test-suites).

[[00_Pytest_Index|Pytest reference]]
