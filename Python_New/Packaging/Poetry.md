---
title: "Managing Python Projects with Poetry"
aliases:
  - "Poetry Commands"
tags:
  - python
  - packaging
  - poetry
  - dependency-management
---

# Managing Python Projects with Poetry

Poetry records supported dependency ranges in `pyproject.toml` and selected releases in `poetry.lock`. Use the project environment to run code against those selections.

## Inspect before changing anything

```bash
poetry --version
poetry env info --executable
poetry show --tree
```

For an existing Poetry 2.2+ project, check whether the selected environment belongs to this checkout. An active external venv can affect selection.

## Typical changes

| Goal | Command |
| --- | --- |
| Select a Python interpreter | `poetry env use python3.12` |
| Add a runtime requirement | `poetry add idna` |
| Add a testing dependency | `poetry add --group test pytest` |
| Resolve declarations | `poetry lock` |
| Exercise the installed project | `poetry run pytest` |
| Produce distributions | `poetry build` |

> [!warning]
> `poetry sync` removes packages outside the selected dependency set. Use it in a dedicated environment.

For a fresh checkout with a committed lock, run `poetry sync` and then `poetry run python -c 'import sys; print(sys.executable)'`. Confirm that the command uses the path reported by Poetry. If the project name differs from the source package, inspect the package mapping before debugging imports.

Practice in [[07_Python_Project_Managers|Comparing uv and Poetry]].

[[00_Python_Index|Python index]]
