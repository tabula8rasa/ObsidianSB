---
title: "10 — Sales Report CLI"
aliases:
  - "Python engineering capstone"
  - "Sales Report CLI"
tags:
  - python
  - python-engineering
  - project
  - packaging
  - uv
---

# 10 — Sales Report CLI

Build a command-line interface (CLI) that reads sales records from a comma-separated values (CSV) file and reports totals by category. Finish by verifying an installed wheel away from the checkout.

## Contract

```csv
category,quantity,unit_price_minor
Tools,2,1250
Service,1,7000
Tools,3,500
```

Multiply each quantity by its unit price in integer minor units. These are synthetic amounts with no currency conversion, tax or rounding rules.

| Category | Quantity | Revenue |
| --- | ---: | ---: |
| Service | 1 | 7000 |
| Tools | 5 | 4000 |
| TOTAL | 6 | 11000 |

Support both interactive and machine-readable output.

```bash
sales-report sales.csv
sales-report --example --format json
python -m sales_report --example
sales-report --version
```

## Acceptance criteria

- Accept a UTF-8 file with or without a byte order mark. Require the exact header shown above. Skip empty records and accept a header alone as a zero report.
- Trim whitespace. Categories must be printable, nonempty and case-sensitive. Sort them lexicographically.
- Require 1–18 ASCII digits per number. Quantity must be positive and price may be zero.
- Read without modifying the file. Reject malformed input before printing a partial report.
- Return exit code `0` on success, `1` for input or read errors, and `2` for invalid command usage, including an invalid path rejected during argument parsing.

## Architecture

```text
CSV stream → core.summarize → SalesReport → JSON or Rich table
                  ↑
           Click command
```

Keep parsing independent of the command line. Tests can then pass an in-memory stream. Package the example CSV with the code so the installed command works in an empty directory.

Use Python 3.12 and 3.13 with uv. The [[10_Python_Capstone_Project_Exercises|exercises]] and [[10_Python_Capstone_Project_Answers|complete solution]] include all required project contents. Generate `uv.lock` locally. The original course’s companion ZIP is unavailable, so exact historical dependency versions may differ.

[[00_Python_Engineering_Index|Course index]] · [[09_Python_Deployment_And_Distribution|Previous · Deploying a Python Application]] · [[10_Python_Capstone_Project_Exercises|Next · Sales Report CLI Exercises]]

> [!note]- Sources and further reading
> - [Python: Import system](https://docs.python.org/3/reference/import.html)
> - [Python: venv](https://docs.python.org/3/library/venv.html)
> - [Python: importlib.resources](https://docs.python.org/3/library/importlib.resources.html)
> - [Python: csv](https://docs.python.org/3/library/csv.html)
> - [Python Packaging User Guide](https://packaging.python.org/en/latest/)
> - [PyPA: Entry points](https://packaging.python.org/en/latest/specifications/entry-points/)
> - [uv: Creating projects](https://docs.astral.sh/uv/concepts/projects/init/)
> - [uv: Configuring projects](https://docs.astral.sh/uv/concepts/projects/config/)
> - [uv: Locking and syncing](https://docs.astral.sh/uv/concepts/projects/sync/)
> - [uv: Build and publish](https://docs.astral.sh/uv/guides/package/)
> - [uv: CLI reference](https://docs.astral.sh/uv/reference/cli/)
> - [Hatch: build](https://hatch.pypa.io/latest/build/)
> - [pytest: Good integration practices](https://docs.pytest.org/en/stable/explanation/goodpractices.html)
> - [Ruff: Configuration](https://docs.astral.sh/ruff/configuration/)
> - [mypy: Config file](https://mypy.readthedocs.io/en/stable/config_file.html)
> - [pip: Secure installs](https://pip.pypa.io/en/stable/topics/secure-installs/)
