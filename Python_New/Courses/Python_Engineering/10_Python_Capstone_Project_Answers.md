---
title: "10 — Sales Report CLI Answers"
aliases: []
tags:
  - python
  - python-engineering
  - packaging
  - project
---

# 10 — Sales Report CLI Answers

Use this implementation to check the [[10_Python_Capstone_Project_Exercises|exercises]]. It keeps the command-line adapter separate from the aggregation function and verifies the packaged resource from a clean environment.

## 1. Prepare the files

Start in a new directory with uv and Python 3.12 available. Use a separate directory if you already have your own solution.

```bash
mkdir "$LAB/sales-answer"
cd "$LAB/sales-answer"
mkdir -p src/sales_report/data tests
touch src/sales_report/py.typed
echo 'Sales Report CLI groups CSV records. Run sales-report --example.' > README.md
uv python pin 3.12
```

Save the following blocks under the indicated paths. The `py.typed` marker declares inline type information for consumers.

### `pyproject.toml`

```toml
[build-system]
requires = ["hatchling==1.27.0"]
build-backend = "hatchling.build"

[project]
name = "python-engineering-sales-report"
version = "0.1.0"
description = "A teaching CLI that summarizes sales CSV files"
readme = "README.md"
requires-python = ">=3.12,<3.14"
dependencies = [
    "click>=8.1,<9",
    "rich>=13,<15",
]

[project.scripts]
sales-report = "sales_report.cli:main"

[dependency-groups]
dev = [
    "pytest>=8,<10",
    "ruff>=0.11,<1",
    "mypy>=1.15,<2",
]

[tool.hatch.build.targets.wheel]
packages = ["src/sales_report"]

[tool.hatch.build.targets.sdist]
include = ["/src", "/tests", "/pyproject.toml", "/README.md"]

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = ["--import-mode=importlib", "-ra"]

[tool.ruff]
target-version = "py312"
line-length = 100

[tool.ruff.lint]
select = ["E4", "E7", "E9", "F", "I", "UP", "B"]

[tool.mypy]
python_version = "3.12"
strict = true
files = ["src/sales_report"]
```

### `src/sales_report/__init__.py`

```python
"""Sales reporting teaching package."""
```

### `src/sales_report/__main__.py`

```python
from sales_report.cli import main

if __name__ == "__main__":
    main()
```

### `src/sales_report/data/example.csv`

```csv
category,quantity,unit_price_minor
Tools,2,1250
Service,1,7000
Tools,3,500
```

## 2. Aggregate one row at a time

The dictionary stores one total per category. For `n` rows and `k` categories, bounded field sizes give $O(n + k \log k)$ time and $O(k)$ extra space. Sorting occurs once at the end.

### `src/sales_report/core.py`

```python
import csv
from collections.abc import Iterable
from dataclasses import dataclass, field

HEADER = ["category", "quantity", "unit_price_minor"]

class ReportError(ValueError):
    """Invalid report input."""

@dataclass
class CategoryTotal:
    category: str
    quantity: int = 0
    revenue_minor: int = 0

@dataclass
class SalesReport:
    rows: int = 0
    total_quantity: int = 0
    total_revenue_minor: int = 0
    categories: list[CategoryTotal] = field(default_factory=list)

def _number(value: str, *, name: str, minimum: int, line: int) -> int:
    value = value.strip()
    if not value.isascii() or not value.isdecimal() or len(value) > 18:
        raise ReportError(f"line {line}: {name} must contain 1-18 ASCII digits")
    number = int(value)
    if number < minimum:
        raise ReportError(f"line {line}: {name} must be >= {minimum}")
    return number

def summarize(lines: Iterable[str]) -> SalesReport:
    reader = csv.reader(lines, strict=True)
    report = SalesReport()
    totals: dict[str, CategoryTotal] = {}

    try:
        if next(reader, None) != HEADER:
            raise ReportError("expected header: " + ",".join(HEADER))

        for row in reader:
            if not row:
                continue
            line = reader.line_num
            if len(row) != 3:
                raise ReportError(f"line {line}: expected exactly three fields")

            category = row[0].strip()
            if not category or not category.isprintable():
                raise ReportError(f"line {line}: category must be non-empty printable text")

            quantity = _number(row[1], name="quantity", minimum=1, line=line)
            unit_price = _number(row[2], name="unit_price_minor", minimum=0, line=line)
            revenue = quantity * unit_price

            total = totals.setdefault(category, CategoryTotal(category))
            total.quantity += quantity
            total.revenue_minor += revenue
            report.rows += 1
            report.total_quantity += quantity
            report.total_revenue_minor += revenue

    except csv.Error as exc:
        raise ReportError(f"line {reader.line_num}: invalid CSV: {exc}") from exc

    report.categories = [totals[category] for category in sorted(totals)]
    return report
```

## 3. Decode and display the report

`TextIOWrapper` handles the optional byte order mark and leaves newline handling to the CSV reader. The original strict type check caught an unsupported `newline` argument on a text-mode resource handle. Opening the resource in binary mode and wrapping it avoids that overload.

### `src/sales_report/cli.py`

```python
import json
from dataclasses import asdict
from importlib.resources import files
from io import TextIOWrapper
from pathlib import Path

import click
from rich.console import Console
from rich.table import Table
from rich.text import Text

from sales_report.core import ReportError, SalesReport, summarize

def _table(report: SalesReport) -> None:
    table = Table(title="Sales report (minor units)")
    table.add_column("Category")
    table.add_column("Quantity", justify="right")
    table.add_column("Revenue", justify="right")

    for category in report.categories:
        table.add_row(Text(category.category), str(category.quantity), str(category.revenue_minor))

    table.add_section()
    table.add_row("TOTAL", str(report.total_quantity), str(report.total_revenue_minor))
    Console().print(table)

@click.command()
@click.version_option(package_name="python-engineering-sales-report")
@click.argument(
    "source",
    required=False,
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
)
@click.option("--example", is_flag=True, help="Use the bundled synthetic CSV.")
@click.option(
    "--format",
    "output_format",
    type=click.Choice(["table", "json"]),
    default="table",
    show_default=True,
)
def main(source: Path | None, example: bool, output_format: str) -> None:
    """Summarize sales from SOURCE or the bundled example."""
    if example == (source is not None):
        raise click.UsageError("provide SOURCE or --example, but not both")

    try:
        if source is None:
            resource = files("sales_report").joinpath("data", "example.csv")
            with (
                resource.open("rb") as raw,
                TextIOWrapper(raw, encoding="utf-8-sig", newline="") as stream,
            ):
                report = summarize(stream)
        else:
            with source.open("r", encoding="utf-8-sig", newline="") as stream:
                report = summarize(stream)
    except (OSError, UnicodeError, ReportError) as exc:
        raise click.ClickException(str(exc)) from exc

    if output_format == "json":
        click.echo(json.dumps(asdict(report), ensure_ascii=False, indent=2))
    else:
        _table(report)
```

## 4. Check behavior and command usage

### `tests/test_core.py`

```python
from io import StringIO

import pytest

from sales_report.core import CategoryTotal, ReportError, SalesReport, summarize

HEADER = "category,quantity,unit_price_minor\n"

def test_grouping_and_sorted_categories() -> None:
    result = summarize(StringIO(HEADER + "Tools,2,1250\nService,1,7000\nTools,3,500\n"))
    assert result == SalesReport(
        rows=3,
        total_quantity=6,
        total_revenue_minor=11000,
        categories=[CategoryTotal("Service", 1, 7000), CategoryTotal("Tools", 5, 4000)],
    )

def test_header_only() -> None:
    assert summarize(StringIO(HEADER)) == SalesReport()

def test_quoted_category_and_zero_price() -> None:
    result = summarize(StringIO(HEADER + '"Tools, rental",2,0\n'))
    assert result.categories == [CategoryTotal("Tools, rental", 2, 0)]

@pytest.mark.parametrize(
    "invalid",
    [
        "",
        "wrong,quantity,unit_price_minor\n",
        HEADER + "Tools,0,10\n",
        HEADER + "Tools,-1,10\n",
        HEADER + "Tools,1,-10\n",
        HEADER + "Tools,1,1.5\n",
        HEADER + "Tools,1,\n",
        HEADER + "Tools,1,10,extra\n",
        HEADER + "Tools,1\n",
        HEADER + ",1,10\n",
        HEADER + "Tools,1234567890123456789,1\n",
        HEADER + '"unclosed,1,10\n',
    ],
)
def test_invalid_csv(invalid: str) -> None:
    with pytest.raises(ReportError):
        summarize(StringIO(invalid))
```

### `tests/test_cli.py`

```python
import json
from pathlib import Path

from click.testing import CliRunner

from sales_report.cli import main

def test_example_json() -> None:
    result = CliRunner().invoke(main, ["--example", "--format", "json"])
    assert result.exit_code == 0
    report = json.loads(result.output)
    assert report["total_revenue_minor"] == 11000
    assert report["total_quantity"] == 6

def test_example_table() -> None:
    result = CliRunner().invoke(main, ["--example"])
    assert result.exit_code == 0
    assert "TOTAL" in result.output
    assert "11000" in result.output

def test_input_with_utf8_bom(tmp_path: Path) -> None:
    source = tmp_path / "input.csv"
    source.write_text("category,quantity,unit_price_minor\nМонтаж,2,25\n", encoding="utf-8-sig")
    result = CliRunner().invoke(main, [str(source), "--format", "json"])
    assert result.exit_code == 0
    assert json.loads(result.output)["total_revenue_minor"] == 50
    assert "Монтаж" in result.output

def test_invalid_file(tmp_path: Path) -> None:
    source = tmp_path / "bad.csv"
    source.write_text("category,quantity,unit_price_minor\nTools,0,1\n", encoding="utf-8")
    result = CliRunner().invoke(main, [str(source), "--format", "json"])
    assert result.exit_code == 1
    assert "quantity must be >= 1" in result.output

def test_missing_input() -> None:
    result = CliRunner().invoke(main, [])
    assert result.exit_code == 2
    assert "provide SOURCE or --example" in result.output

def test_two_inputs(tmp_path: Path) -> None:
    source = tmp_path / "input.csv"
    source.write_text("category,quantity,unit_price_minor\n", encoding="utf-8")
    result = CliRunner().invoke(main, [str(source), "--example"])
    assert result.exit_code == 2

def test_version() -> None:
    result = CliRunner().invoke(main, ["--version"])
    assert result.exit_code == 0
    assert "0.1.0" in result.output
```

## 5. Verify the development environment

```bash
uv lock
uv sync --locked
uv run --locked pytest -q
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked sales-report --example --format json
uv run --locked python -c 'import sales_report; print(sales_report.__file__)'
UV_PROJECT_ENVIRONMENT="$LAB/check313" uv run --locked --python 3.13 pytest -q
```

Expect 22 tests to pass on each interpreter. The default editable installation resolves to `src/sales_report`. The JSON result includes `total_quantity = 6` and `total_revenue_minor = 11000`.

## 6. Check the release outside the checkout

Use a fresh `dist` directory so the glob selects a single release. These commands install only into a new environment.

```bash
uv build
uvx twine check dist/*
python3 -m zipfile -l dist/*.whl
tar -tzf dist/*.tar.gz
uv venv --python 3.12 "$LAB/recipient"
uv pip install --python "$LAB/recipient/bin/python" dist/*.whl
mkdir "$LAB/empty"
cd "$LAB/empty"
"$LAB/recipient/bin/sales-report" --example --format json > cli.json
"$LAB/recipient/bin/python" -m sales_report --example --format json > module.json
cmp cli.json module.json
"$LAB/recipient/bin/python" - <<'PY'
import json
from pathlib import Path
import sales_report

print(sales_report.__file__)
assert json.loads(Path("cli.json").read_text())["total_revenue_minor"] == 11000
PY
```

`cmp` should be silent and the path should contain `site-packages`. This test checks package discovery, the generated launcher and the CSV resource. A successful editable test alone cannot establish those properties.

## 7. Choose what to deliver

- For maintainers, share the source, tests, README, `pyproject.toml` and generated `uv.lock`. Leave environments and caches out.
- For an offline machine, follow the [[Python_Wheelhouse|wheelhouse procedure]] using the matching Python and platform.
- For a one-off run, execute `uvx --from /absolute/path/to/release.whl sales-report --example` with a compatible interpreter.
- For a new release, update the project version and version test together, refresh the lock and repeat the checks. No public upload is required.

[[00_Python_Engineering_Index|Course index]] · [[10_Python_Capstone_Project_Exercises|Previous · Sales Report CLI Exercises]] · [[10_Python_Capstone_Project|Project brief]]
