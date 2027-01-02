---
title: "SQLAlchemy Session Lifecycle"
aliases:
  - "Session"
  - "SQLAlchemy Session"
  - "SQLAlchemy ORM Session"
tags:
  - python
  - sqlalchemy
  - orm
  - postgresql
  - transactions
---

# SQLAlchemy Session Lifecycle

A SQLAlchemy **Session** tracks mapped objects and coordinates changes within a unit of work. Its identity map lets two lookups of the same primary key refer to one live Python object.

## Observe one account through its lifecycle

Save this SQLAlchemy 2.0 example as `accounts.py`. Its SQLite database lasts only for this process.

```python
from sqlalchemy import create_engine, inspect, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

class Base(DeclarativeBase):
    pass

class Account(Base):
    __tablename__ = "accounts"
    id: Mapped[int] = mapped_column(primary_key=True)
    owner: Mapped[str]
    balance: Mapped[int]

engine = create_engine("sqlite://")
Base.metadata.create_all(engine)

if __name__ == "__main__":
    with Session(engine) as session:
        account = Account(owner="Alice", balance=1000)
        print(inspect(account).transient)
        session.add(account)
        print(inspect(account).pending)
        session.flush()
        print(inspect(account).persistent)
        same = session.get(Account, account.id)
        print(same is account)
        session.commit()
    print(inspect(account).detached)
```

All five checks print `True`. Before the flush the new instance is pending. The flush inserts a row and gives the instance a database identity. The session can now retrieve it by key from memory while it remains live and unexpired.

```text
transient → add → pending → flush → persistent → close → detached
                                        ↓
                                 delete + flush
                                        ↓
                                     deleted → commit → detached
```

Rolling back a flushed deletion restores a persistent instance. Rolling back an insertion made in the same transaction returns that new object to transient state.

## Why another query can still run

`session.get(Account, 1)` first checks the identity map. An ordinary `select(Account).where(Account.owner == "Alice")` still queries the database to find matching keys. The mapper can reuse the existing instance when processing the [[SQLAlchemy_Result|result]]. Clean persistent objects normally have weak references in the identity map.

| Operation | Observable effect |
|---|---|
| `account.balance += 50` | The instance becomes a candidate for update in `session.dirty` |
| `session.expire(account)` | Loaded attributes are invalidated for a later read |
| `session.refresh(account)` | A query reloads values visible to the transaction now |
| `session.expunge(account)` | The instance leaves the session |

Flush changes you want to keep before expiring or refreshing an object. Both operations can discard unflushed values. After a default commit, attributes expire. Reading an expired attribute after closing the session can raise `DetachedInstanceError`. Read the needed values inside the session or return a separate data object.

## Choose a lifetime

Reuse the engine and a `sessionmaker` factory. Give each unit of work its own session and each concurrent async task its own `AsyncSession`. A session context closes resources. Use a [[SQLAlchemy_Transactions|transaction context]] for automatic commit or rollback.

## Sources

[Session basics](https://docs.sqlalchemy.org/en/20/orm/session_basics.html) · [Object states](https://docs.sqlalchemy.org/en/20/orm/session_state_management.html) · [Session API](https://docs.sqlalchemy.org/en/20/orm/session_api.html)

[[00_Python_Index|Python index]]
