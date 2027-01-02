---
title: "Python Virtual Environments"
aliases:
  - "venv Troubleshooting"
tags:
  - python
  - packaging
  - venv
  - virtual-environments
---

# Python Virtual Environments

A virtual environment isolates installed Python packages for one interpreter. Select the interpreter first and create the environment in the project directory.

## Create and verify

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip --version
.venv/bin/python -c 'import sys; print(sys.executable, sys.prefix != sys.base_prefix)'
```

Expect the project’s executable and `True`. On Windows use `.venv\Scripts\python.exe`.

## Optional activation in Bash

```bash
source .venv/bin/activate
command -v python
python -m pip check
deactivate
```

Activation prepends the environment’s executable directory to `PATH`. A scheduler or service can call the full path directly.

## Diagnose a surprising import

1. Print `sys.executable` inside the failing process, including an editor or notebook.
2. Inspect `module.__file__` and `sys.path` for shadowing or a custom `PYTHONPATH`.
3. Check `include-system-site-packages` in `pyvenv.cfg` if global libraries appear.

Recreate environments after moving a project. Launchers may contain absolute paths. Share [[Python_Lock_Files|dependency inputs]] with collaborators.

Practice in [[03_Python_Virtual_Environments|Virtual Environments]].

[[00_Python_Index|Python index]]
