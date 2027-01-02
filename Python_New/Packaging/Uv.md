---
title: "Managing Python Projects with uv"
aliases:
  - "uv Project Commands"
tags:
  - python
  - packaging
  - uv
  - dependency-management
---

# Managing Python Projects with uv

Use `uv add` for a dependency that belongs to the project. Use `uv pip install` for a local environment change you do not intend to record.

## Choose the operation

| Goal | Command | Result |
| --- | --- | --- |
| Add a runtime requirement | `uv add idna` | Declaration, lock and environment updated |
| Add a development tool | `uv add --dev pytest` | Development group updated |
| Resolve without installing | `uv lock` | Lock file refreshed |
| Verify the lock | `uv lock --check` | Fails if a refresh is required |
| Execute a project command | `uv run --locked pytest` | Runs against the project environment |
| Execute an isolated tool | `uvx ruff --version` | Tool dependencies kept separate |

## Restore a checkout

> [!warning]
> Exact synchronization can remove packages installed manually. Use a dedicated project environment.

```bash
uv sync --locked
uv run --locked python -c 'import sys; print(sys.executable)'
uv tree
```

Check the interpreter path and dependency tree. If `--locked` rejects a change, compare `pyproject.toml` and `uv.lock` before regenerating the lock. For an application, commit both files together.

Practice in [[07_Python_Project_Managers|Comparing uv and Poetry]].

[[00_Python_Index|Python index]]
