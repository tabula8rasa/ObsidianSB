---
title: "Alembic Commands"
aliases:
  - "Alembic CLI"
  - "Alembic Cheat Sheet"
tags:
  - python
  - alembic
  - sqlalchemy
  - migrations
---

# Alembic Commands

Run `alembic current` to see the revision recorded in the **connected database**. Run `alembic heads` to see the tips of the revision graph **on disk**. A difference tells you which history to investigate.

## Inspect before changing anything

Run commands from the directory containing the [[Alembic_Configuration|configuration]]. Replace `REV` with a revision ID.

| Command | Question |
|---|---|
| `alembic current -v` | Which revisions does this database record? |
| `alembic heads` | Which revisions have no children? |
| `alembic history --verbose` | How are the revision files connected? |
| `alembic show REV` | What are this revision's parents, message and path? |
| `alembic branches` | Where does history fork? |
| `alembic check` | Would autogeneration detect pending operations? |

Open the script at the reported path to inspect the actual upgrade and downgrade code.

## Create and apply revisions

| Command | Effect |
|---|---|
| `alembic revision --autogenerate -m "add reason"` | Draft changes by comparing metadata with the database |
| `alembic revision -m "backfill reasons"` | Create a blank script for a manual change |
| `alembic upgrade REV:head --sql` | Render SQL starting from a known revision |
| `alembic upgrade +1` | Apply the next revision on an unambiguous path |
| `alembic upgrade head` | Apply outstanding changes up to the single head |

Review every [[Alembic_Migrations|migration]] and confirm the database URL before applying it.

## Reconcile two heads

Two developers can create revisions `B` and `C` from the same `A`. If the project expects one head, review both for incompatible changes. For compatible branches, create and inspect a merge script.

```bash
alembic merge heads -m "merge order changes"
alembic heads
```

```text
    B
   / \
  A   D
   \ /
    C
```

Revision `D` has both parents. One head remains, and the history still contains the fork. A merge script alone cannot resolve conflicting changes to the same column. Intentionally independent branches may need separate targets.

## Reverse or mark a revision

> [!warning] Check recovery first
> A downgrade can destroy rows or columns. Inspect every affected `downgrade()` and verify a recovery plan before executing it. Stamping can leave version metadata out of sync with the physical schema.

| Command | Effect |
|---|---|
| `alembic downgrade -1` | Run one reverse step on a linear history |
| `alembic downgrade REV` | Reverse changes down to the target |
| `alembic downgrade base` | Reverse the managed history as far as its scripts allow |
| `alembic stamp REV` | Update revision metadata without running migrations |

Use `stamp` only after independently verifying that the existing schema matches `REV`. See the [Alembic command reference](https://alembic.sqlalchemy.org/en/latest/api/commands.html).

[[00_Python_Index|Python index]]
