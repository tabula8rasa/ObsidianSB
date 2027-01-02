---
title: "Alembic Migrations"
aliases:
  - "Database Migrations with Alembic"
  - "Alembic Autogenerate"
tags:
  - python
  - alembic
  - sqlalchemy
  - migrations
---

# Alembic Migrations

An Alembic **revision** describes a change to the database. Generating the file leaves the application tables untouched. Applying the revision runs its `upgrade()` function.

## 1. Create the orders table

Use the empty SQLite database and `Order` model from [[Alembic_Configuration|Alembic configuration]].

```bash
alembic revision --autogenerate -m "create orders"
```

Inspect the new script in `migrations/versions/`. Its `revision` identifies this change. The initial `down_revision` is `None`. Look for `op.create_table("orders", ...)` and a primary key on `id`.

After confirming the target is the disposable database, apply the reviewed script.

```bash
alembic upgrade head
alembic current
```

The database now has `orders` and an `alembic_version` entry. The current revision should match `alembic heads` for this single branch.

## 2. Add a cancellation reason

Add this attribute inside `Order` in `models.py` on Python 3.10+.

```python
cancellation_reason: Mapped[str | None] = mapped_column(nullable=True)
```

```bash
alembic revision --autogenerate -m "add cancellation reason to orders"
```

The second script points to the first revision. Existing orders can keep a `NULL` reason. Inspect both directions before running either one.

> [!warning] Data loss
> The downgrade below drops every recorded reason. A generated drop and add can also disguise a rename. Replace that pair with an explicit rename supported by your database.

```python
from alembic import op
import sqlalchemy as sa

def upgrade():
    op.add_column("orders", sa.Column("cancellation_reason", sa.String(), nullable=True))

def downgrade():
    op.drop_column("orders", "cancellation_reason")
```

## 3. Check the actual schema

```bash
alembic upgrade head
alembic current
python -c "import sqlite3; print([r[1] for r in sqlite3.connect('orders.db').execute('PRAGMA table_info(orders)')])"
```

```text
['id', 'cancellation_reason']
```

A revision marker records history. Inspecting columns also checks the physical schema. Commit the model and migration together.

## Review before deployment

Autogeneration compares the live database with imported metadata. Examine indexes, foreign keys, unnamed constraints and type conversions. Write explicit data transformations for existing rows. For a required new field, consider adding it as nullable, backfilling, then enforcing the constraint once all writers supply it.

Test upgrades from the previous revision as well as from an empty database. In a rolling deployment, keep the schema compatible with application versions that still serve requests.

See [[Alembic_Commands|Alembic commands]] and [what autogeneration can detect](https://alembic.sqlalchemy.org/en/latest/autogenerate.html#what-does-autogenerate-detect).

[[00_Python_Index|Python index]]
