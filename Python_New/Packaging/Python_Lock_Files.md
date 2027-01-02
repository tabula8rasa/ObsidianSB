---
title: "Python Lock Files and Requirements"
aliases: []
tags:
  - python
  - packaging
  - lock-files
  - pip-tools
---

# Python Lock Files and Requirements

A lock file records a resolution for a supported set of environments. Keep it alongside the project inputs so a clean installation can use the same selections.

| Input | Meaning |
| --- | --- |
| `pyproject.toml` | Supported Python and declared dependencies |
| `requirements.txt` | pip instructions, which may include ranges, exact pins or hashes |
| `constraints.txt` | Limits versions only if the package is requested |
| `pip freeze` | Snapshot of installed distributions, potentially including unrelated tools |
| `uv.lock` or `poetry.lock` | Manager-specific resolved packages and conditions |
| `pylock.toml` | Standardized lock format, subject to tool support |

## Repeat a pip-tools resolution

Use a disposable environment with pip-tools installed. Choose a fresh directory because compilation writes `requirements.txt`.

```bash
echo 'idna>=3.10,<4' > requirements.in
pip-compile --generate-hashes requirements.in
python -m pip install --require-hashes -r requirements.txt
python -m pip check
```

Inspect the exact release and hashes in the generated file. Repeat on each target Python and platform where dependency markers differ.

> [!warning]
> `pip-sync` can uninstall unrelated packages in its target environment. Run it only in a dedicated environment.

For a uv project run `uv sync --locked`. If the lock is stale, review the declaration and refresh deliberately using [[Uv|uv’s project commands]].

Practice in [[04_Python_Dependency_Resolution_And_Locks|Dependency Resolution and Locks]].

[[00_Python_Index|Python index]]
