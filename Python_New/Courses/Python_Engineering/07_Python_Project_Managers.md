---
title: "07 — Comparing uv and Poetry"
aliases:
  - "uv and Poetry"
  - "Python project managers"
tags:
  - python
  - python-engineering
  - uv
  - poetry
  - dependency-management
  - project-management
---

# 07 — Comparing uv and Poetry

Compare uv and Poetry by running the same test and console command in independent project copies. Each manager resolves declared requirements into its own lock format.

## 1. Prepare two clean copies

Complete lesson 06 first. Install uv and Poetry 2.2 or newer outside the project environments. Start from a shell without an active venv.

```bash
mkdir "$LAB/07"
for tool in uv poetry; do
    mkdir "$LAB/07/$tool"
    cd "$LAB/06"
    cp -r src tests README.md pyproject.toml "$LAB/07/$tool/"
done
```

Use only these disposable copies. Synchronization can remove packages outside the chosen dependency set.

## 2. Compare the results

```bash
cd "$LAB/07/uv"
uv lock
uv sync --locked
uv run --locked pytest
uv run --locked domain-encode пример.рф
uv run --locked python -c 'import sys; print(sys.executable)'
```

For the Poetry copy, append this table to `$LAB/07/poetry/pyproject.toml` to make the package location explicit. Keep the existing setuptools build backend.

```toml
[tool.poetry]
packages = [{ include = "domain_tool", from = "src" }]
```

```bash
cd "$LAB/07/poetry"
poetry lock
poetry sync
poetry run pytest
poetry run domain-encode пример.рф
poetry env info --executable
```

Both commands should print `xn--e1afmkfd.xn--p1ai`. Compare `uv.lock` and `poetry.lock`. The package metadata agrees even if selected dependency versions differ.

## Practice

In the uv copy, run `uv pip install packaging`. Check whether `pyproject.toml` changed. Then run `uv add packaging` and inspect the dependency list again. Only the latter records a direct project requirement. Repeat with `poetry add packaging` in the other copy.

Use one manager as the authority for a shared project. See [[Uv|uv commands]] and [[Poetry|Poetry commands]].

| Alternative | Useful when |
| --- | --- |
| PDM | The project already uses PDM dependency groups and locking |
| Hatch | You need named environments and scripted tasks |
| conda | You manage Python alongside native libraries and other runtimes |

[[00_Python_Engineering_Index|Course index]] · [[06_Python_Build_And_Publish|Previous · Building and Checking Distributions]] · [[08_Python_Versions_And_Isolated_Tools|Next · Python Versions and Isolated Tools]]

> [!note]- Sources and further reading
> - [Installing uv](https://docs.astral.sh/uv/getting-started/installation/)
> - [uv — project structure and lockfile](https://docs.astral.sh/uv/concepts/projects/layout/)
> - [uv — locking and syncing](https://docs.astral.sh/uv/concepts/projects/sync/)
> - [uv — managing dependencies](https://docs.astral.sh/uv/concepts/projects/dependencies/)
> - [uv — CLI reference](https://docs.astral.sh/uv/reference/cli/)
> - [Poetry — basic usage](https://python-poetry.org/docs/basic-usage/)
> - [Poetry — managing dependencies](https://python-poetry.org/docs/managing-dependencies/)
> - [Poetry — CLI](https://python-poetry.org/docs/cli/)
> - [Poetry — pyproject.toml](https://python-poetry.org/docs/pyproject/)
> - [Poetry export plugin](https://github.com/python-poetry/poetry-plugin-export)
> - [PDM — managing dependencies](https://pdm-project.org/latest/usage/dependency/)
> - [Hatch — environments](https://hatch.pypa.io/latest/environment/)
> - [Conda — managing environments](https://docs.conda.io/projects/conda/en/latest/user-guide/tasks/manage-environments.html)
