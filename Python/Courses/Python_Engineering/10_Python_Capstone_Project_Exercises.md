---
title: "10 — Sales Report CLI Exercises"
aliases: []
tags:
  - python
  - python-engineering
  - packaging
  - project
---

# 10 — Sales Report CLI Exercises

Build the [[10_Python_Capstone_Project|Sales Report CLI]] from a clean directory. Complete each check before consulting the [[10_Python_Capstone_Project_Answers|worked solution]].

## 1. Set up the project

```bash
mkdir "$LAB/sales-report"
cd "$LAB/sales-report"
mkdir -p src/sales_report/data tests
touch src/sales_report/__init__.py src/sales_report/py.typed
uv python pin 3.12
```

Write `README.md` with usage instructions. Save the sample from the project brief in `src/sales_report/data/example.csv`.

Use Hatchling to build distribution `python-engineering-sales-report` at version `0.1.0`. Map `sales-report` to `sales_report.cli:main`. Declare Click and Rich for users and pytest, Ruff and mypy in the development group. Set the supported interval to `>=3.12,<3.14`.

## 2. Implement and test the core

1. Write `summarize(lines)` in `src/sales_report/core.py`. Store one running total per category.
2. Test the sample, a header alone, a quoted comma, zero quantity and a malformed row.
3. Read a bad row after a valid one. Verify that the caller receives an error and no report.

## 3. Implement the command

Implement `cli.py` and `__main__.py`. Test a real path and the embedded resource. The JSON output must decode to this object.

```json
{
  "rows": 3,
  "total_quantity": 6,
  "total_revenue_minor": 11000,
  "categories": [
    {"category": "Service", "quantity": 1, "revenue_minor": 7000},
    {"category": "Tools", "quantity": 5, "revenue_minor": 4000}
  ]
}
```

Verify that supplying both a path and `--example` gives exit code `2`. Feed a valid file with zero quantity and check for exit code `1` and empty standard output.

## 4. Verify and build

```bash
uv lock
uv sync --locked
uv run --locked pytest
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv build
```

Repeat tests with the other supported Python version. If a tool fails, identify which behavior it checks before changing code.

## 5. Prove that the release stands alone

Inspect the wheel for `example.csv`, `py.typed` and the CLI entry point. Install the wheel into a fresh virtual environment and change to an empty directory. Compare the installed command with `python -m sales_report`. Both must report revenue `11000`. Resolve the imported package path and confirm that it no longer points to `src`.

[[00_Python_Engineering_Index|Course index]] · [[10_Python_Capstone_Project|Previous · Sales Report CLI]] · [[10_Python_Capstone_Project_Answers|Next · Sales Report CLI Answers]]
