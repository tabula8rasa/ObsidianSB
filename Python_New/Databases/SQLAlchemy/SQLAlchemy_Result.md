---
title: "SQLAlchemy Result"
aliases:
  - "SQLAlchemy Result Methods"
  - "SQLAlchemy Row Formats"
tags:
  - python
  - sqlalchemy
  - sql
---

# SQLAlchemy Result

Choose **what one row should look like**, then **how many rows you expect**. In SQLAlchemy 2.0, `result.scalars().one()` asks for one row and extracts its first column.

## Pick a row format

For `SELECT id, owner FROM accounts`, suppose the only record is `(1, "Alice")`.

| Expression | Value from one row | Useful when |
|---|---|---|
| `result.one()` | `Row` with `row.id` and `row[0]` | You need both columns |
| `result.scalars().one()` | `1` | You need one column or one mapped entity |
| `result.mappings().one()` | `RowMapping` with `row["owner"]` | You access values by key |
| `result.tuples().one()` | The same runtime row, typed for tuple unpacking | A type checker needs tuple types in 2.0 |

Use `dict(row)` on a mapping or `tuple(row)` on a regular row to create built-in containers. `scalars(index=1)` selects the second column.

## Decide how many rows are acceptable

| Method | Empty | One row | Several rows |
|---|---|---|---|
| `all()` | Empty sequence | Sequence of one | All remaining rows |
| `first()` | `None` | Row | First row, discards the rest |
| `one()` | `NoResultFound` | Row | `MultipleResultsFound` |
| `one_or_none()` | `None` | Row | `MultipleResultsFound` |
| `fetchmany(100)` on `Result` | Empty sequence | Sequence of one | Up to 100 remaining rows |

`first()` closes the result. Add `ORDER BY` and `LIMIT 1` to the query when the database should pick a particular first row and return only that row. Fetching batches alone does not guarantee server-side streaming.

## Try two independent reads

```python
from sqlalchemy import create_engine, text

engine = create_engine("sqlite://")
with engine.begin() as conn:
    conn.execute(text("CREATE TABLE accounts (id INTEGER PRIMARY KEY, owner TEXT)"))
    conn.execute(text("INSERT INTO accounts VALUES (1, 'Alice')"))
    stmt = text("SELECT id, owner FROM accounts WHERE id = :id")
    row = conn.execute(stmt, {"id": 1}).mappings().one_or_none()
    print(dict(row) if row is not None else None)
    print(conn.execute(stmt, {"id": 1}).scalar_one())
```

```text
{'id': 1, 'owner': 'Alice'}
1
```

Each execution has its own cursor. `scalar()` reads the first value without checking for duplicates. `scalar_one()` and `scalar_one_or_none()` enforce the corresponding row counts. With a nullable column, `scalar_one_or_none()` cannot distinguish a missing row from one SQL `NULL`.

## Original visual reference

![[Pasted image 20261228142929.png|900]]

For ORM queries, see [[SQLAlchemy_Session_Lifecycle|SQLAlchemy Session]]. See also the [SQLAlchemy 2.0 Result API](https://docs.sqlalchemy.org/en/20/core/connections.html#sqlalchemy.engine.Result).

[[00_Python_Index|Python index]]
