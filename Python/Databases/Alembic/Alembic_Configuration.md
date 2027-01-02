---
title: "Alembic Configuration"
aliases:
  - "Alembic env.py"
  - "Alembic Metadata"
tags:
  - python
  - alembic
  - sqlalchemy
  - migrations
---

# Alembic Configuration

Alembic needs a **database URL** to inspect the current schema and **SQLAlchemy metadata** to describe your intended schema. Configure both in the same environment that imports your application.

## 1. Create a disposable project

From an empty directory with an active virtual environment, run the following commands.

```bash
python -m pip install "SQLAlchemy>=2.0,<2.1" alembic
alembic init migrations
```

| File | Responsibility |
|---|---|
| `alembic.ini` | Script directory, import path, connection and logging settings |
| `migrations/env.py` | Load models, configure the connection, run revisions |
| `migrations/script.py.mako` | Template for new revisions |
| `migrations/versions/` | Versioned Python scripts |

In `alembic.ini`, replace the example connection line under `[alembic]` with this local URL. Run commands from the same directory to keep the relative path stable.

```ini
sqlalchemy.url = sqlite:///orders.db
```

## 2. Register the tables

Save `models.py` beside `alembic.ini`. Leave schema creation to migrations.

```python
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

class Base(DeclarativeBase):
    pass

class Order(Base):
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(primary_key=True)
```

In `migrations/env.py`, replace `target_metadata = None` with these lines.

```python
from models import Base
target_metadata = Base.metadata
```

If classes live in other modules, import those modules too. Their class definitions populate `Base.metadata` when Python executes them.

```bash
python -c "from models import Base; print(sorted(Base.metadata.tables))"
alembic current
```

Expect `['orders']` and no applied revision yet. If a model is missing, fix the imports before accepting generated drops.

## 3. Choose the connection mode

- **Online** runs migrations through a live connection. The generated `env.py` passes that connection and `target_metadata` to `context.configure()` inside the online path.
- **Offline** renders SQL using the configured dialect. Once revisions exist, `alembic upgrade base:head --sql` prints the full upgrade script. Specify a known starting revision for an existing database. Autogeneration needs schema inspection.
- **Async driver** projects can start with `alembic init -t async migrations` instead of the generic template. The async connection runs the synchronous migration callback through `await connection.run_sync(do_run_migrations)`. Revision functions still use regular `def`.

For deployed applications, read the URL from runtime settings. When passing an encoded URL to `config.set_main_option("sqlalchemy.url", url.replace("%", "%%"))`, escape percent signs for config interpolation. Keep credentials out of version control.

Continue with [[Alembic_Migrations|the first migration]]. See [Alembic tutorial](https://alembic.sqlalchemy.org/en/latest/tutorial.html) and [asyncio integration](https://alembic.sqlalchemy.org/en/latest/cookbook.html#using-asyncio-with-alembic).

[[00_Python_Index|Python index]]
