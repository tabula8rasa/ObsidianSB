---
title: "10. Итоговый проект — от исходников до воспроизводимого релиза"
aliases:
  - Python engineering capstone
  - Sales Report CLI
tags:
  - python
  - python-engineering
  - project
  - packaging
  - uv
stage: 10
---

# 10. Итоговый проект

> [!abstract] Цель
> Пройти весь путь от пустого каталога до установленной программы у получателя.
>
> - [[00_Python_Engineering_Roadmap|Карта курса]]
> - [[09_Deployment_and_Distribution|Предыдущая глава: доставка]]
> - [10_Capstone_Sales_Report.zip](10_Capstone_Sales_Report.zip) — сопутствующий архив с фактическим uv.lock, исходниками, тестами и настройками проверенного проекта. Скачай его рядом с конспектом. Он пригодится для сверки после самостоятельной работы.

# Часть I. Проектирование приложения

## 1. Что создаём

**Sales Report CLI** — утилита для чтения CSV с позициями продаж, расчёта общей выручки и агрегации по категориям. Поддерживает два выхода: таблица для человека и JSON для другой программы.

Все значения синтетические, цены выражены в целочисленных условных минимальных единицах. Никаких валютных, налоговых или бухгалтерских правил в проекте нет.

Входной CSV:

```csv
category,quantity,unit_price_minor
Tools,2,1250
Service,1,7000
Tools,3,500
```

| Категория | Количество | Цена | Выручка |
|---|---:|---:|---:|
| Tools | 2 | 1250 | 2500 |
| Service | 1 | 7000 | 7000 |
| Tools | 3 | 500 | 1500 |
| Итого | 6 | — | 11000 |

Результат группировки:

| Категория | Количество | Выручка |
|---|---:|---:|
| Service | 1 | 7000 |
| Tools | 5 | 4000 |
| TOTAL | 6 | 11000 |

Интерфейс готовой программы:

```bash
sales-report ./sales.csv
sales-report ./sales.csv --format json
sales-report --example
sales-report --example --format json
sales-report --version
sales-report --help
```

## 2. Контракт программы

- Вход: UTF-8 CSV, включая UTF-8 BOM.
- Заголовок: строго category,quantity,unit_price_minor.
- Категория: непустой печатный текст после удаления крайних пробелов.
- Количество: целое положительное число; цена: целое неотрицательное число.
- Числовые поля после удаления пробелов содержат 1–18 ASCII-цифр.
- Повторяющиеся категории суммируются, регистр категорий сохраняется.
- Результат сортируется лексикографически по Python.
- CSV только с корректным заголовком даёт нулевой отчёт; пустые записи пропускаются.
- Ошибка входных данных не приводит к печати частичного отчёта.
- Исходный файл не изменяется.
- При успехе код завершения 0; при ошибке чтения/данных 1; при нарушении правил вызова CLI 2.
- Python >=3.12,<3.14; проверяем обе minor-ветки.
- Разработческие зависимости отделены от runtime.

Целочисленная арифметика в минимальных единицах устраняет ошибки представления binary floating point именно в этом учебном умножении и суммировании. Реальный финансовый продукт требует отдельных правил валюты и округления.

## 3. Архитектура

```mermaid
flowchart TD
    I["CSV file / bundled example"] --> R["core.summarize"]
    C["Click CLI"] --> I
    C --> R
    R --> M["SalesReport + CategoryTotal"]
    M --> J["JSON serializer"]
    M --> T["Rich table"]
    J --> O["stdout"]
    T --> O
```

| Компонент | Ответственность |
|---|---|
| core.py | Парсинг, валидация, расчёт |
| cli.py | Аргументы, открытие файла, вывод, коды выхода |
| __main__.py | Запуск через python -m |
| data/example.csv | Упакованный учебный ресурс |
| tests/ | Проверка поведения |
| pyproject.toml | Metadata, build backend, CLI, конфигурация |
| uv.lock | Разрешённые зависимости |
| .venv/ | Установленная рабочая среда |
| dist/ | Артефакты релиза |

Ядро не импортирует Click и Rich. Оно принимает Iterable[str] и возвращает SalesReport. Поэтому расчёт тестируется через StringIO, без создания файлов. Позднее можно добавить HTTP API, использующий ту же функцию.

## 4. Что берём из предыдущих глав

| Этап | Применение |
|---|---|
| [[01_Python_Execution_and_Imports|01. Запуск и импорт]] | src layout, sys.path, python -m |
| [[02_Pip_PyPI_and_Distributions|02. pip и PyPI]] | Distribution, metadata, installer |
| [[03_Virtual_Environments|03. venv]] | Отдельные окружения автора и получателя |
| [[04_Dependency_Resolution_and_Locks|04. Lock]] | uv lock, tree, export, hashes |
| [[05_Pyproject_TOML|05. pyproject]] | PEP 621, build-system, groups |
| [[06_Build_and_Publish|06. Сборка]] | Hatchling, wheel, sdist, entry point |
| [[07_Uv_Poetry_and_Project_Managers|07. Менеджеры]] | uv как менеджер проекта |
| [[08_Python_Versions_and_Tools|08. Версии Python]] | Python 3.12/3.13, uvx |
| [[09_Deployment_and_Distribution|09. Доставка]] | Source ZIP, wheelhouse, smoke test |

Выбираем wheel для пользователя с Python и source archive для разработчика. Docker не нужен как обязательная часть этой CLI: у неё нет долгоживущего серверного процесса. Самостоятельная platform-specific сборка PyInstaller рассмотрена на предыдущем этапе.

# Часть II. От пустого каталога до установленного проекта

## 5. Лаборатория

Команды предназначены для Linux/Bash. Требуются uv и доступ к package index при первоначальной установке.

```bash
uv --version
uv python list --only-installed
python3 --version
```

В проверке: Debian 13 x86_64, CPython 3.12.16 и 3.13.5, uv 0.13.15.

```bash
LAB="$(mktemp -d)"
export LAB
export UV_CACHE_DIR="$LAB/cache"

mkdir -p "$LAB/sales-report/src/sales_report/data"
mkdir -p "$LAB/sales-report/tests"
cd "$LAB/sales-report"
uv python pin 3.12
pwd
```

Сохраняй LAB в текущем терминале. Не создавай новую LAB в середине эксперимента. Если открываешь второй терминал, передай ему реальный путь к первой лаборатории.

Не заменяем системный Python и не используем sudo pip.

> [!tip] Быстрый старт
> После проверки структуры можешь распаковать подготовленный ZIP и выполнить из каталога sales-report:
> 
> ```bash
> uv sync --locked
> uv run --locked sales-report --example --format json
> ```
>
> Для обучения лучше вручную выполнить разделы 6–15. uv.lock генерируется, перепечатывать его вручную не надо.

## 6. Целевая структура

```text
sales-report/
├── .gitignore
├── .python-version
├── README.md
├── pyproject.toml
├── uv.lock                # создаст uv
├── src/
│   └── sales_report/
│       ├── __init__.py
│       ├── __main__.py
│       ├── cli.py
│       ├── core.py
│       ├── py.typed
│       └── data/
│           └── example.csv
└── tests/
    ├── test_cli.py
    └── test_core.py
```

После синхронизации появится .venv, после сборки dist. Они не входят в исходный ZIP.

Три разных имени:

| Объект | Имя |
|---|---|
| Distribution | python-engineering-sales-report |
| Import package | sales_report |
| Console script | sales-report |

Имя distribution используется resolver и installer. Имя import package — системой импорта. Console script — оболочкой.

src layout вынуждает корректно установить package: текущий каталог не содержит sales_report/ непосредственно. Flat layout иногда скрывает повреждённую установку, если Python случайно импортирует исходники из рабочей директории.

## 7. pyproject.toml — декларация целевого проекта

Создай файл полностью. Он совпадает с файлом в проверенном ZIP.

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

### 7.1. Разделы и их потребители

| Раздел | Потребитель | Назначение |
|---|---|---|
| build-system | Build frontend | Какой backend вызвать |
| project | Backend/resolver/installer | Metadata и runtime deps |
| project.scripts | Backend и installer | Console entry point |
| dependency-groups.dev | uv | Инструменты разработки |
| tool.hatch.build.targets | Hatchling | Состав дистрибутивов |
| tool.pytest.ini_options | pytest | Тестовая конфигурация |
| tool.ruff | Ruff | Формат и lint rules |
| tool.mypy | mypy | Статическая проверка типов |

Используем Hatchling 1.27.0 — зафиксированный build backend. uv вызывает его через интерфейсы Python packaging. Сам Hatch CLI для сборки не нужен.

Click и Rich находятся в runtime dependencies. pytest, Ruff и mypy входят в dev-группу: они требуются автору для контроля качества, а не получателю программы.

### 7.2. Четыре типа версий

```text
Project version: 0.1.0
Python version:  3.12.16
Click version:   8.5.1
Hatchling:       1.27.0
uv version:      0.13.15
```

requires-python сообщает границу заявленной поддержки. .python-version содержит выбор ветки 3.12 для локальной работы. Диапазоны runtime deps описывают допустимые пакеты. Lock фиксирует согласованный результат разрешения; build-system отдельно определяет backend.

## 8. Служебные файлы

### 8.1. .gitignore

```gitignore
.venv/
__pycache__/
*.py[cod]
.pytest_cache/
.ruff_cache/
.mypy_cache/
dist/
build/
*.egg-info/
release/
.env
.env.*
!.env.example
```

Репозиторий содержит код и lock, не содержит готового venv и кешей. Это позволяет каждому разработчику создать свою среду.

### 8.2. README.md

````markdown
# Sales report CLI — Python engineering capstone

The program groups a CSV of sales lines by category. Values use integer minor units;
no currency conversion, tax calculation, or real sales data is involved.

## Setup (Python 3.12 or 3.13, uv)

```bash
uv sync --locked
uv run --locked sales-report --example --format json
uv run --locked pytest
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv build
```

## CSV input

```csv
category,quantity,unit_price_minor
Tools,2,1250
Service,1,7000
Tools,3,500
```

Run `uv run --locked sales-report /path/to/sales.csv --format json`.
Use `--format table` (default) for a terminal table. The program prints a report,
does not modify the input, and rejects malformed data without printing partial results.

This is a teaching artifact, not a publicly published package.
````

README используется в metadata wheel благодаря readme = "README.md". В предыдущей главе минимальный проект получил warning twine check о long_description. Здесь описание корректно оформлено.

Лицензия и авторство намеренно не назначены от твоего имени. ZIP — учебный проект; при публичном распространении выбери лицензию и заполни нужные метаданные.

## 9. Ядро вычисления — src/sales_report/core.py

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

### 9.1. Что происходит при import core

CPython находит модуль, получает исполняемые code objects и исполняет его верхнеуровневый код. Импортирует csv, collections.abc, dataclasses. Создаёт класс ReportError, dataclass-классы и функции в namespace модуля.

Определение функции не означает вызов. summarize исполняется, когда её вызывает CLI или тест.

### 9.2. Алгоритм

```mermaid
flowchart TD
    A["csv.reader"] --> B{"Header корректный?"}
    B -->|Нет| X["ReportError"]
    B -->|Да| C["Прочитать запись"]
    C --> D{"EOF?"}
    D -->|Да| G["Отсортировать категории и вернуть отчет"]
    D -->|Нет| E{"Поля корректны?"}
    E -->|Нет| X
    E -->|Да| F["qty*price; обновить totals"]
    F --> C
```

Обрабатываем записи последовательно. Храним агрегаты по категориям, не список всех продаж. При n строках и k категориях, при условии ограниченных размеров чисел и строк, время O(n + k log k), память O(k) плюс данные текущей записи.

field(default_factory=list) создаёт каждому SalesReport отдельный список. reader.line_num относится к прочитанным физическим строкам CSV; quoted CSV-запись может занимать несколько строк.

ReportError — отдельная ожидаемая ошибка входа, чтобы CLI мог выдать понятное сообщение вместо traceback.

## 10. CLI — src/sales_report/cli.py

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

Click читает args, обрабатывает help/version, валидирует параметры и выдаёт ожидаемые exit codes. Rich рисует таблицу. Мы преобразуем dataclass в обычные структуры через asdict, после чего стандартный json формирует JSON.

Text(category.category) обрабатывает название категории как текст, а не как Rich markup.

### 10.1. Почему importlib.resources

Нельзя предполагать, что src/sales_report/data/example.csv существует относительно рабочего каталога пользователя. После установки wheel он находится внутри установленного package.

files("sales_report") даёт объект ресурса package. Для встроенного файла читаем bytes stream, TextIOWrapper декодирует UTF-8 BOM и передаёт CSV-парсеру текст с newline="".

Первая реализация использовала Traversable.open с параметром newline в текстовом режиме. mypy strict указал, что typed overload не поддерживает этот аргумент. Мы исправили способ открытия через TextIOWrapper. Вторая диагностика относилась к вызову Click get_text_stream в обёртке Console: используем стандартный stdout Rich. После этих исправлений строгая проверка типов и тесты прошли. Это пример пользы диагностики до выпуска, а не подавления ошибок типизации.

## 11. Входные точки и ресурс

### 11.1. src/sales_report/__init__.py

```python
"""Sales reporting teaching package."""
```

### 11.2. src/sales_report/__main__.py

```python
from sales_report.cli import main

if __name__ == "__main__":
    main()
```

### 11.3. src/sales_report/data/example.csv

```csv
category,quantity,unit_price_minor
Tools,2,1250
Service,1,7000
Tools,3,500
```

### 11.4. py.typed

```bash
touch src/sales_report/py.typed
```

Этот пустой маркер PEP 561 обозначает наличие inline type hints в установленном package. Type hints не превращают Python в статически типизированный язык и не валидируют данные автоматически.

### 11.5. Два пути к одному main

```mermaid
flowchart LR
    A["sales-report"] --> B["generated console script"]
    B --> C["sales_report.cli:main"]
    D["python -m sales_report"] --> E["sales_report/__main__.py"]
    E --> C
    C --> F["Click and core"]
```

project.scripts — запись metadata. Installer на её основе создаёт команду. Файл __main__.py обеспечивает python -m. Непосредственный запуск cli.py не является заявленным интерфейсом.

## 12. Эксперимент: пакет ещё не установлен

```bash
cd "$LAB/sales-report"
uv venv --python 3.12 "$LAB/empty-env"
"$LAB/empty-env/bin/python" -c 'import importlib.util; print(importlib.util.find_spec("sales_report"))'
```

Фактический результат: None.

Пакет лежит в src/, а в новом venv нет установленного distribution. import machinery не находит его. Не заменяем установку постоянным PYTHONPATH.

```bash
"$LAB/empty-env/bin/python" -c 'import sys; print(*sys.path, sep="\n")'
cat "$LAB/empty-env/pyvenv.cfg"
```

Это демонстрация первого и третьего этапов курса: путь импорта и виртуальное окружение — разные сущности. Python существует, но нужный package недоступен.

## 13. uv lock — разрешаем зависимости

```bash
uv lock
uv lock --check
uv tree --locked
```

Фактический результат в проверенной среде: Resolved 17 packages.

Дерево для Linux:

```text
python-engineering-sales-report v0.1.0
├── click v8.5.1
├── rich v14.3.4
│   ├── markdown-it-py v4.4.0
│   │   └── mdurl v0.1.2
│   └── pygments v2.21.1
├── mypy v1.20.2 (group: dev)
│   ├── librt v0.17.0
│   │   └── mypy-extensions v1.2.0
│   ├── mypy-extensions v1.2.0
│   ├── pathspec v1.1.1
│   └── typing-extensions v4.16.0
├── pytest v9.2.0 (group: dev)
│   ├── iniconfig v2.3.1
│   ├── packaging v26.4
│   ├── pluggy v1.7.0
│   └── pygments v2.21.1
└── ruff v0.17.8 (group: dev)
```

Прямые runtime: click, rich. Транзитивные runtime: markdown-it-py, mdurl, pygments. Dev: mypy, pytest, ruff и их зависимости. В lock также присутствует условный colorama для Windows из графа pytest; в Linux он не устанавливается.

### 13.1. Читаем lock как TOML

```bash
python3 - <<'PY'
import tomllib
from pathlib import Path

lock = tomllib.loads(Path("uv.lock").read_text())
print("lock records:", len(lock["package"]))
for pkg in lock["package"]:
    print(pkg["name"], pkg.get("version"), pkg.get("source"))
PY
```

Фактические фрагменты:

```text
click 8.5.1 {'registry': 'https://pypi.org/simple'}
python-engineering-sales-report 0.1.0 {'editable': '.'}
rich 14.3.4 {'registry': 'https://pypi.org/simple'}
```

Lock содержит версии, источники, условные зависимости и данные артефактов. Он разрешает больше одного целевого окружения в рамках заявленной совместимости. Граф Windows может отличаться от Linux.

17 — количество package records в сохранённом lock. Новый lock из изменившегося repository index может иметь иной граф. Чтобы получить проверенные версии, используй готовый uv.lock.

Не редактируй lock вручную. Изменения требований описываем через uv add/remove или pyproject.toml и повторный lock.

## 14. uv sync — материализуем окружение

```bash
uv sync --locked
uv pip list
cat .venv/pyvenv.cfg
```

В проверке установилось 16 пакетов, включая текущий проект, runtime и dev. Отличие от 17 записей lock объясняется условием платформы.

```mermaid
flowchart LR
    D["pyproject.toml"] --> R["uv lock"]
    R --> L["uv.lock"]
    L --> S["uv sync --locked"]
    S --> C["Cache/download distributions"]
    S --> B["Build root package editable"]
    C --> V[".venv/site-packages"]
    B --> V
    V --> E[".venv/bin/sales-report"]
```

В стандартном рабочем процессе uv установил root project editable. При изменении core.py Python использует обновлённый исходник, поэтому повторная сборка wheel не требуется для запуска разработчиком. Но именно поэтому позднее проверяем готовый wheel отдельно.

### 14.1. Исследование установленного проекта

```bash
.venv/bin/python - <<'PY'
import sys
import sales_report
from importlib.metadata import distribution
dist = distribution("python-engineering-sales-report")
print("executable:", sys.executable)
print("prefix:", sys.prefix)
print("base:", sys.base_prefix)
print("package:", sales_report.__file__)
print("distribution:", dist.version)
print(dist.read_text("entry_points.txt"))
PY
```

Фактические свойства с сокращёнными путями:

```text
prefix: LAB/sales-report/.venv
base: PREFIX_312
package: LAB/sales-report/src/sales_report/__init__.py
distribution: 0.1.0
[console_scripts]
sales-report = sales_report.cli:main
```

Импорт ведёт в src из-за editable установки. После обычной установки wheel это будет site-packages получателя.

### 14.2. Почему activate необязателен

```bash
.venv/bin/python -m sales_report --example
.venv/bin/sales-report --example
uv run --locked sales-report --example
```

В первом способе мы явно выбираем Python. Во втором сгенерированный launcher содержит путь к Python venv. В третьем uv выбирает проектное окружение и запускает команду в нём.

Активация:
```bash
source .venv/bin/activate
command -v python
command -v sales-report
deactivate
```

Activation меняет PATH и служебные настройки shell; не создаёт новую VM или CPython.

## 15. Физический путь запуска

```bash
head -n 8 .venv/bin/sales-report
ls -l .venv/bin/python*
.venv/bin/python -c 'import sales_report; print(sales_report.__spec__)'
```

Launcher в Linux содержит shebang выбранного Python и обвязку вызова main. Точный текст зависит от installer; изучай фактический файл.

```mermaid
flowchart TD
    A["Shell: sales-report"] --> B["PATH / explicit filename"]
    B --> C["Console script"]
    C --> D["CPython executable"]
    D --> E["Interpreter initialization / site"]
    E --> F["Import sales_report.cli"]
    F --> G["Import click, rich, core"]
    G --> H["Call Click command"]
    H --> I["Read CSV and aggregate"]
    I --> J["stdout / exit code"]
```

Это тот же механизм, который изучали в начале курса: ОС запускает executable, CPython инициализируется, система импорта находит module specs и создаёт модульные объекты, затем исполняется entry function.

# Часть III. Тестирование и контроль качества

## 16. Unit tests — tests/test_core.py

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

Тестовый цикл:
- Arrange: создать вход в StringIO.
- Act: функция summarize.
- Assert: ожидаемый SalesReport или ReportError.

pytest.mark.parametrize создаёт отдельные случаи из списка входов. Поэтому число выполненных тестов больше числа функций test_*.

Тестируем структурированный объект, а не оконное оформление таблицы. Это отделяет корректность расчёта от представления.

## 17. CLI tests — tests/test_cli.py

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

CliRunner.invoke вызывает Click-команду внутри тестового процесса, перехватывает stdout/stderr и фиксирует exit code. tmp_path — изолированная временная директория fixture. Проверяем импортируемую CLI-логику, не обязательно внешний launcher.

Проверены JSON, таблица, UTF-8 BOM, кириллица, неверный CSV, ошибки вызова и версия distribution.

## 18. Запускаем четыре независимые проверки

```bash
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked pytest -q
```

Фактический результат после исправлений:
```text
All checks passed!
7 files already formatted
Success: no issues found in 4 source files
...................... [100%]
22 passed
```

| Инструмент | Проверяет | Не доказывает |
|---|---|---|
| Ruff check | Настроенные lint rules | Правильность вычисления |
| Ruff format --check | Формат без изменения файлов | Корректность типов |
| mypy strict | Согласованность статических типов | Отсутствие runtime-ошибок |
| pytest | Реальное поведение на тестовых случаях | Корректность на всех возможных данных |

mypy сконфигурирован для src/sales_report и минимального заявленного Python 3.12. Это не статическая проверка всех tests. Тесты выполняются отдельно.

## 19. Ручное выполнение

```bash
uv run --locked sales-report --example
uv run --locked sales-report --example --format json
uv run --locked sales-report --version
uv run --locked sales-report --help
```

Фактическая таблица:

```text
   Sales report (minor units)
┏━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━━━┓
┃ Category ┃ Quantity ┃ Revenue ┃
┡━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━━━┩
│ Service  │        1 │    7000 │
│ Tools    │        5 │    4000 │
├──────────┼──────────┼─────────┤
│ TOTAL    │        6 │   11000 │
└──────────┴──────────┴─────────┘
```

JSON:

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

Вывод реальной программы имеет дополнительные отступы внутри объектов; значения ключей совпадают.

Версия: sales-report, version 0.1.0.

## 20. Собственный CSV и ошибки

```bash
cat > "$LAB/input.csv" <<'CSV'
category,quantity,unit_price_minor
Software,2,1000
Service,1,500
Software,3,200
CSV

uv run --locked sales-report "$LAB/input.csv" --format json
```

Ожидаемый результат: 3 строки, количество 6, выручка 3100; Service 1/500, Software 5/2600.

```bash
cat > "$LAB/bad.csv" <<'CSV'
category,quantity,unit_price_minor
Tools,0,100
CSV

if uv run --locked sales-report "$LAB/bad.csv" --format json; then
    echo "Unexpected success"
else
    rc=$?
    printf 'Expected failure, exit code=%s\n' "$rc"
fi
```

Ожидаем Error: line 2: quantity must be >= 1 и код 1. Именно эта ошибка проверена в CLI-тесте. Коды выхода важны для shell scripts, CI и schedulers.

## 21. Две версии Python

Не обязательно пересоздавать рабочую .venv. Например:

```bash
UV_PROJECT_ENVIRONMENT="$LAB/venv313" uv sync --locked --python 3.13
UV_PROJECT_ENVIRONMENT="$LAB/venv313" uv run --locked --python 3.13 pytest -q
"$LAB/venv313/bin/python" --version
```

UV_PROJECT_ENVIRONMENT задаёт отдельный абсолютный путь окружения. Если Python 3.13 отсутствует, установи его через uv python install 3.13.

В фактической проверке Python 3.13 использовался в отдельной распакованной копии исходного ZIP (раздел 26), а не в этом альтернативном каталоге. На Python 3.12.16 и 3.13.5 прошли все 22 теста. Это проверка двух конкретных CPython на Linux, не всех систем.

# Часть IV. Сборка и анализ артефактов

## 22. Editable != готовый wheel

```text
Editable install:
    .venv/site-packages -> src/sales_report

Wheel install:
    recipient/.venv/site-packages/sales_report/
```

Если data/example.csv забыли включить в wheel, source-тесты могут пройти: файл есть в src. Поэтому итоговые проверки выполняем на установленном артефакте.

## 23. Build frontend и backend

```bash
cd "$LAB/sales-report"
uv lock --check
uv build
ls -lh dist
```

Фактический вывод:

```text
Building source distribution...
Building wheel from source distribution...
Successfully built dist/python_engineering_sales_report-0.1.0.tar.gz
Successfully built dist/python_engineering_sales_report-0.1.0-py3-none-any.whl
```

В проверке sdist занимает 3881 байт, wheel 4693 байта.

```mermaid
flowchart LR
    A["pyproject build-system"] --> F["uv build frontend"]
    F --> I["Isolated build env"]
    I --> H["Hatchling 1.27.0"]
    H --> S["sdist"]
    S --> W["wheel"]
```

Runtime lock не фиксирует автоматически каждую транзитивную build-зависимость. Для полной воспроизводимости build также контролируют build inputs, системную среду и сохраняют готовый distribution с checksum.

Имя wheel:

```text
python_engineering_sales_report-0.1.0-py3-none-any.whl
```

py3-none-any указывает, что сам wheel не содержит платформенного ABI. Requires-Python ограничивает поддерживаемые версии; теги самого wheel не гарантируют совместимость всех зависимостей.

## 24. Инспекция wheel и sdist

```bash
WHEEL="$LAB/sales-report/dist/python_engineering_sales_report-0.1.0-py3-none-any.whl"
SDIST="$LAB/sales-report/dist/python_engineering_sales_report-0.1.0.tar.gz"
export WHEEL SDIST

python3 -m zipfile -l "$WHEEL"
tar -tzf "$SDIST"
```

Проверенный состав wheel:
```text
sales_report/__init__.py
sales_report/__main__.py
sales_report/cli.py
sales_report/core.py
sales_report/py.typed
sales_report/data/example.csv
python_engineering_sales_report-0.1.0.dist-info/METADATA
python_engineering_sales_report-0.1.0.dist-info/WHEEL
python_engineering_sales_report-0.1.0.dist-info/entry_points.txt
python_engineering_sales_report-0.1.0.dist-info/RECORD
```

В sdist включены тесты согласно build configuration. В wheel — нет. Полный uv.lock предоставлен в исходном ZIP; он не является обязательным содержимым distribution.

### 24.1. Проверяем метаданные

```bash
python3 - <<'PY'
import os
from zipfile import ZipFile
base = "python_engineering_sales_report-0.1.0.dist-info"
with ZipFile(os.environ["WHEEL"]) as wheel:
    for filename in ("METADATA", "WHEEL", "entry_points.txt", "RECORD"):
        print("\n==", filename, "==")
        print(wheel.read(base + "/" + filename).decode())
PY
```

Ключевые поля:
```text
Name: python-engineering-sales-report
Version: 0.1.0
Requires-Python: <3.14,>=3.12
Requires-Dist: click<9,>=8.1
Requires-Dist: rich<15,>=13
```

Порядок ограничений может быть нормализован backend. Pytest, Ruff и mypy не входят в runtime Requires-Dist.

```ini
[console_scripts]
sales-report = sales_report.cli:main
```

Console script ещё не представлен как готовый исполняемый файл в wheel. Installer создаст launcher в нужном окружении.

## 25. Проверка dist через twine

```bash
uvx twine check dist/*
```

Фактически:
```text
Checking dist/python_engineering_sales_report-0.1.0-py3-none-any.whl: PASSED
Checking dist/python_engineering_sales_report-0.1.0.tar.gz: PASSED
```

Оба результата без warnings. Указание readme = "README.md" дало корректное описание. Twine check не проверяет всего поведения программы. Он не публикует пакет и не подтверждает права на публичное имя.

# Часть V. Доставка и получатель

## 26. Первый способ: исходный ZIP

ZIP содержит 13 файлов:

```text
sales-report/.gitignore
sales-report/.python-version
sales-report/README.md
sales-report/pyproject.toml
sales-report/src/sales_report/__init__.py
sales-report/src/sales_report/__main__.py
sales-report/src/sales_report/cli.py
sales-report/src/sales_report/core.py
sales-report/src/sales_report/data/example.csv
sales-report/src/sales_report/py.typed
sales-report/tests/test_cli.py
sales-report/tests/test_core.py
sales-report/uv.lock
```

Распакуй готовый ZIP в отдельную папку.

```bash
mkdir -p "$LAB/from-archive"
python3 -m zipfile -e /path/to/10_Capstone_Sales_Report.zip "$LAB/from-archive"
cd "$LAB/from-archive/sales-report"
uv sync --locked --python 3.13
uv run --locked --python 3.13 pytest -q
uv run --locked --python 3.13 sales-report --example --format json
.venv/bin/python --version
```

Подставь реальное место скачанного архива. Фактическая проверка прошла: 22 passed, total_revenue_minor 11000, Python 3.13.5.

ZIP не содержит исходный .venv, кеши и сторонние wheels. Код и lock позволяют восстановить окружение самостоятельно.

## 27. Второй способ: экспорт runtime

Вернись в исходный проект:

```bash
cd "$LAB/sales-report"

uv export --locked \
    --no-default-groups \
    --no-emit-project \
    --format requirements-txt \
    --output-file "$LAB/requirements-runtime.txt"
```

Получатель может использовать pip, а не uv. Экспортирует только нужные runtime requirements с hashes, без текущего проекта и dev tooling.

```bash
grep -E '^[a-zA-Z][a-zA-Z0-9_-]*==' "$LAB/requirements-runtime.txt"
```

В проверке:
```text
click==8.5.1
markdown-it-py==4.4.0
mdurl==0.1.2
pygments==2.21.1
rich==14.3.4
```

Не копируй сокращённый список выше вместо экспорта: реальный requirements-runtime.txt содержит --hash для каждого соответствующего requirement. Сохранённый файл нужен для установки с --require-hashes.

## 28. Wheelhouse — подготовка локальных distributions

На стороне автора:

```bash
mkdir -p "$LAB/wheelhouse"
python3 -m pip download \
    --only-binary=:all: \
    --require-hashes \
    -r "$LAB/requirements-runtime.txt" \
    -d "$LAB/wheelhouse"
cp "$WHEEL" "$LAB/wheelhouse/"

(
    cd "$LAB/wheelhouse"
    sha256sum *.whl > SHA256SUMS
    sha256sum -c SHA256SUMS
)
```

Нужен Python с установленным pip; если в системном окружении его нет, используй отдельное venv с pip. Не устанавливай глобально через sudo pip.

Получаем 5 wheels зависимостей и 1 wheel проекта. Для другой платформы или нативных зависимостей нужно собирать/скачивать совместимые файлы для целевой ОС, ABI и архитектуры.

SHA256SUMS покрывает конкретные передаваемые wheels; хеши в requirements дополнительно связывают runtime graph с выбранными дистрибутивами. Хеш сам по себе не удостоверяет автора: контрольный манифест надо передать через доверенный канал.

## 29. Получатель устанавливает wheel в новый venv

```bash
uv venv --seed --python 3.12 "$LAB/recipient-wheel"
cd "$LAB"
(
    cd "$LAB/wheelhouse"
    sha256sum -c SHA256SUMS
)

"$LAB/recipient-wheel/bin/python" -m pip install \
    --no-index \
    --find-links="$LAB/wheelhouse" \
    --require-hashes \
    -r "$LAB/requirements-runtime.txt"

"$LAB/recipient-wheel/bin/python" -m pip install \
    --no-index \
    --no-deps \
    "$LAB/wheelhouse/python_engineering_sales_report-0.1.0-py3-none-any.whl"

"$LAB/recipient-wheel/bin/python" -m pip check
"$LAB/recipient-wheel/bin/sales-report" --example --format json
"$LAB/recipient-wheel/bin/python" -m sales_report --version
```

Фактический итог:
```text
Successfully installed python-engineering-sales-report-0.1.0
No broken requirements found.
...
"rows": 3,
"total_quantity": 6,
"total_revenue_minor": 11000,
...
python -m sales_report, version 0.1.0
```

Принцип: сначала locked runtime, затем wheel с --no-deps. Не разрешаем зависимости проекта второй раз из широких диапазонов.

--no-index отключает обращение к package index, а --find-links указывает локальные файлы. Это не запрет сети на уровне ОС. В лаборатории подготовка Python, seed pip и wheelhouse выполнена заранее; физическая сеть не отключалась. Для закрытого контура подготовь runtime и installer тоже.

### 29.1. Подтверждаем независимость от исходного project/.venv

```bash
"$LAB/recipient-wheel/bin/python" - <<'PY'
import importlib.metadata as m
import sales_report
import sys

print(sys.executable)
print(sales_report.__file__)
print(m.version("python-engineering-sales-report"))
print(sorted(d.metadata["Name"] for d in m.distributions()))
PY
```

Фактический путь: LAB/recipient-wheel/lib/python3.12/site-packages/sales_report/__init__.py.

В окружении recipient установлены distribution проекта, Click, Rich, markdown-it-py, mdurl, Pygments и pip. Нет pytest, Ruff и mypy. Данные примера сформировались из package resource внутри wheel. Это проверка готового артефакта вне исходного каталога.

## 30. Третий способ: sdist

```bash
uv venv --python 3.13 "$LAB/recipient-sdist"
uv pip install --python "$LAB/recipient-sdist/bin/python" "$SDIST"
cd "$LAB"
"$LAB/recipient-sdist/bin/sales-report" --example --format json
```

Проверено на 3.13.5: uv построил wheel из sdist и установил его. JSON соответствует ожидаемым 11000.

sdist требует build dependencies и build environment. Установка sdist с разрешением metadata не применяет исходный runtime lock автоматически. Для контролируемого релиза предпочтителен уже проверенный wheel + экспорт.

## 31. Четвёртый способ: CLI через uvx

```bash
uvx --python 3.13 --from "$WHEEL" sales-report --example --format json
```

Запуск проверен. uvx установил wheel и его runtime dependencies в tool environment, отдельно от project/.venv. Получен тот же JSON.

Для постоянной утилиты можно использовать:
```bash
# Дополнительный вариант, не требуется для лаборатории
uv tool install --python 3.13 "$WHEEL"
sales-report --example
uv tool uninstall python-engineering-sales-report
```

uvx и uv tool при установке обычного wheel разрешают требования metadata, если явно не предоставлены ограничения/подходящий источник. Они не наследуют uv.lock автора автоматически.

## 32. Публикация

В этом курсе не публикуем учебное имя на реальный PyPI или TestPyPI. Публикация — отдельное осознанное действие.

Для реальной:
1. Выбрать доступное имя, лицензию, подходящие metadata.
2. Создать новый versioned release.
3. Выполнить build и smoke test.
4. Подготовить токен через доверенный механизм.
5. Отправить только утверждённые артефакты на разрешённый index.
6. Проверить установку из него.

Инструкции по index и twine upload находятся в главах 06 и 09. Не добавляй секреты в исходный ZIP и не складывай release с токенами в build context.

# Часть VI. Выпуск, диагностика и повторяемость

## 33. Smoke test на готовом артефакте

```mermaid
flowchart TD
    A["Source tests in editable venv"] --> B["uv build"]
    B --> C["Inspect wheel metadata and resources"]
    C --> D["New receiver venv"]
    D --> E["Install locked runtime + wheel"]
    E --> F["Execute CLI"]
    F --> G{"Expected result?"}
    G -->|Да| H["Artifact accepted"]
    G -->|Нет| I["Fix and rebuild"]
```

Автоматизируем основную проверку:

```bash
"$LAB/recipient-wheel/bin/sales-report" --example --format json \
    > "$LAB/recipient-output.json"

python3 - "$LAB/recipient-output.json" <<'PY'
import json
import sys
from pathlib import Path

report = json.loads(Path(sys.argv[1]).read_text())
assert report["rows"] == 3
assert report["total_quantity"] == 6
assert report["total_revenue_minor"] == 11000
assert [category["category"] for category in report["categories"]] == ["Service", "Tools"]
print("Smoke test passed")
PY
```

Фактический результат: Smoke test passed.

В отличие от pytest в source directory, здесь проверяется внешний launcher, содержимое установленного wheel и установленный runtime graph. Это проверяет именно тот формат, который будем передавать.

## 34. Выбираем состав релиза

Для разработчика передаём source project:

```text
sales-report/
├── src/
├── tests/
├── pyproject.toml
├── uv.lock
├── .python-version
├── README.md
└── .gitignore
```

Для пользователя Python, устанавливающего без package index:

```text
sales-report-release-0.1.0/
├── requirements-runtime.txt
├── wheelhouse/
│   ├── click-....whl
│   ├── markdown_it_py-....whl
│   ├── mdurl-....whl
│   ├── pygments-....whl
│   ├── rich-....whl
│   ├── python_engineering_sales_report-0.1.0-py3-none-any.whl
│   └── SHA256SUMS
└── README.md
```

Мы выдаём source ZIP; wheelhouse создаётся командами главы. Не включаем сторонние wheels, кеши и виртуальные окружения в исходный архив.

Если получателю не нужен Python вообще, следует собрать и проверить отдельный PyInstaller bundle для его платформы. Это не wheel и не часть текущего ZIP.

## 35. Повторяемый сценарий выпуска

Пример локального release-скрипта Linux/Bash:

```bash
#!/usr/bin/env bash
set -euo pipefail

uv lock --check
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked pytest -q

OUT="$(mktemp -d)"
uv build --out-dir "$OUT/dist"
uvx twine check "$OUT/dist/"*

uv export --locked --no-default-groups --no-emit-project \
  --format requirements-txt --output-file "$OUT/requirements-runtime.txt"

(
  cd "$OUT/dist"
  sha256sum *.whl *.tar.gz > SHA256SUMS
)
echo "Release artifacts: $OUT"
```

Это шаблон, а не отдельный файл из ZIP. Команды его отдельных этапов были проверены в лаборатории; скрипт как единый автоматизированный pipeline не запускался. После сборки добавь smoke test в новом venv по разделу 33.

set -euo pipefail останавливает shell script при многих ошибках, отсутствии переменной и ошибке внутри pipeline. Это не замена явной обработке ожидаемых ошибок.

### 35.1. Почему в скрипте нет upload

Build выполняет преобразование исходников в artifacts. Publish распространяет эти artifacts. Это разные операции с разными последствиями. Автоматическое upload до проверки и разрешения публикации может привести к распространению неподготовленной версии.

CI в следующем модуле можно использовать для запуска тех же команд на чистой машине. Локальная проверка и CI должны выполнять один и тот же контракт, а не отличающиеся команды без причины.

## 36. Новая версия программы

Работай в отдельной копии проекта:
1. Измени контракт, например добавь отдельный режим группировки.
2. Допиши тесты.
3. Измени project.version на 0.2.0.
4. Выполни uv lock и uv sync --locked.
5. Запусти lint, type checker, pytest.
6. Собери wheel/sdist новой версии.
7. Установи их в отдельное окружение и проведи smoke test.

Версия distribution, строка --version и имя wheel должны быть согласованы.

Не подменяй содержимое ранее выданного release с тем же номером. Хеши могут не совпасть, а получатели получат разные программы, называющиеся одинаково.

## 37. Чек-лист готовности

- [ ] Функциональный контракт определён.
- [ ] Имена distribution/package/CLI различимы и согласованы.
- [ ] Версия Python зафиксирована/ограничена корректно.
- [ ] pyproject.toml описывает runtime, build и dev независимо.
- [ ] uv.lock сохранён и проверяется.
- [ ] Рабочая среда восстановлена.
- [ ] Ruff, mypy и pytest прошли.
- [ ] Wheel и sdist собраны.
- [ ] Metadata и package resources проверены.
- [ ] Wheel установлен в новое окружение.
- [ ] Реальная CLI команда работает вне первоначального src.
- [ ] Зависимости получателя не включают инструменты разработки.
- [ ] Сохранены release metadata, checksum и ограничения совместимости.
- [ ] Нет секретов, локальных кешей и абсолютных host paths в source archive.

# Часть VII. Сводная карта курса

## 38. Как работает единый жизненный цикл

```mermaid
flowchart TD
    A["Пользователь: sales-report --example"]
    A --> B["Shell разрешает launcher"]
    B --> C["CPython executable"]
    C --> D["venv: prefix / sys.path"]
    D --> E["Import package + dependencies"]
    E --> F["Click main"]
    F --> G["Resource + core logic"]
    G --> H["Rich table / JSON"]
    J["pyproject.toml"] --> K["Resolution: uv lock"]
    K --> L["uv.lock"]
    L --> M["uv sync / pip install deps"]
    J --> N["Build backend"]
    N --> O["wheel"]
    O --> M
    M --> D
```

Две связанные цепочки:
- Runtime: shell → executable → CPython → импорт → вызов функции.
- Engineering: декларация → resolution → build → distribution → installation → окружение.

Runtime не обязан выполнять build/resolution при каждом вызове. Например, обычная команда recipient-wheel/bin/sales-report запускает Python из уже установленного venv.

## 39. Кто за что отвечает

| Инструмент/объект | Вход | Выход | Не делает |
|---|---|---|---|
| CPython | Код, модуль | Исполнение | Dependency resolution |
| Import system | Имя модуля | Module object | Скачивание произвольных пакетов из PyPI |
| pip | Distribution requirements | Установленные пакеты | Управление версиями Python |
| PyPI | Distribution upload | Package index | Исполнение приложения |
| venv | Base Python | Изолированное окружение | Package lock |
| pyenv | Версия Python | Установка/shims | Runtime dependency graph |
| uv python | Запрос версии | Managed Python | Изменение работающего процесса |
| pyproject.toml | Декларация автора | Metadata/config | Исполнение программы |
| uv lock | Требования, источники | uv.lock | Создание работающей ОС |
| uv sync | Декларация + lock | .venv | Публикация пакета |
| uv build | Source + backend | Wheel/sdist | Серверный runtime |
| Hatchling/setuptools | Build hooks | Distribution | Dependency index |
| twine | Distribution | Проверка/upload | Установка зависимостей |
| pipx / uv tool | CLI distribution | Tool env + launcher | Security sandbox |
| uvx | CLI requirement | Временный запуск | Наследование project/.venv |
| pytest | Test cases | Pass/fail | Гарантия для всех входов |
| Ruff | Source/config | Lint и format | Проверка бизнес-логики |
| mypy | Type hints | Статическая диагностика | Runtime validation |
| Docker | Dockerfile/context | Image/container | Написание кода |
| PyInstaller | Entry script | Executable bundle | Cross-compilation |

## 40. Выбор команды

| Ситуация | Команда |
|---|---|
| Какой интерпретатор запущен? | python -c 'import sys; print(sys.executable)' |
| Поставить другую версию | uv python install / pyenv install |
| Выбрать Python локально | uv python pin / pyenv local |
| Добавить runtime dep | uv add PACKAGE |
| Добавить инструмент разработки | uv add --dev PACKAGE |
| Посмотреть дерево | uv tree --locked |
| Восстановить среду | uv sync --locked |
| Запустить команду проекта | uv run --locked COMMAND |
| Разовая личная утилита | uvx COMMAND |
| Собрать distribution | uv build |
| Проверить metadata | uvx twine check dist/* |
| Установить wheel | pip install / uv pip install |
| Зафиксировать runtime для pip | uv export |
| Передать source | ZIP/Git + lock |
| Передать среду сервера | Docker image либо wheel + supervisor |
| Поставить CLI без Python | Platform-specific bundle |

## 41. Диагностика ошибок

| Симптом | Проверить | Исправление |
|---|---|---|
| ModuleNotFoundError | sys.executable, sys.path, installed package | Установка в правильное окружение |
| CLI not found | PATH, .venv/bin, entry_points.txt | Настроить/создать launcher |
| Wrong CLI version | type -a sales-report, metadata | Использовать явный путь нужного окружения |
| uv lock --check failed | Декларация и lock | Обновить релиз у автора |
| Source tests pass, wheel fails | Package resources / dist metadata | Проверить и пересобрать wheel |
| --no-index не находит dep | Полнота wheelhouse, ABI, tags | Подготовить совместимый набор |
| Python mismatch | requires-python и реальная версия | Выбрать поддерживаемый Python |
| Таблица вместо JSON | --format | Указать json явно |
| Неверный exit code | Ошибка данных или usage | Проверить контракт и вывод |

Умный диагностический набор:

```bash
pwd
type -a python sales-report
uv python list --only-installed
uv python find
cat .python-version
cat .venv/pyvenv.cfg
.venv/bin/python -c 'import sys; print(sys.executable); print(sys.prefix); print(sys.base_prefix)'
.venv/bin/python -c 'import sales_report; print(sales_report.__file__)'
uv tree --locked
uv pip list
uv lock --check
```

Не переставляй всё наугад. Определи, где произошло расхождение: PATH → Python → venv → import → resolver → build → runtime.

# Часть VIII. Итоговая самостоятельная работа

## 42. Контрольные задания

### A. Ответь без терминала

- Почему import sales_report не сработал в empty-env?
- Чем distribution отличается от import package?
- Почему python -m sales_report работает?
- Что создаёт launcher sales-report?
- Почему lock содержит 17 records, а Linux venv — 16 пакетов?
- Почему pytest не входит в runtime Requires-Dist?
- Почему wheel занимает байты, а не весь размер venv?
- Почему его установка может потребовать другие distributions?

### B. Изменение editable и старого wheel

1. В отдельной копии измени example.csv.
2. Запусти CLI в editable venv.
3. Запусти ранее установленный wheel в независимом recipient.
4. Сравни результаты.
5. Создай новый релиз, пересобери wheel и проверь снова.

Ожидаемое свойство: editable отразит новую версию source, старый distribution не изменится.

### C. Нарушение lock

1. Распакуй ZIP в копию.
2. Измени ограничение в pyproject.toml (например, Click >=8.2,<9).
3. Проверь uv lock --check и uv sync --locked.
4. Если декларация делает lock неактуальным, получишь отказ проверки.
5. Обнови lock у разработчика, повтори тесты и выпуск.

Не меняй единственный сохранённый релиз и не исправляй ошибку при помощи --frozen на получателе.

### D. Упаковка без ресурса

1. В тестовой копии измени build config для исключения CSV package data из wheel.
2. Сравни editable тесты, ZIP-содержимое wheel и запуск recipient CLI.
3. Восстанови корректную build configuration.

Смысл: неполный wheel может пройти проверку исходников. Необходимо проверять сам distribution.

### E. Повторяемая доставка

1. Сгенерируй runtime export и wheelhouse.
2. Создай checksum manifest.
3. Передай другу только release inputs, не .venv.
4. Пусть получатель установит зависимости и wheel.
5. Проведи smoke test.
6. Запиши точную систему, Python и версии инструментов.

## 43. Самооценка по десяти этапам

- [ ] 01. Понимаю запуск Python: executable, import, sys.path, module object, python -m.
- [ ] 02. Отличаю distribution, PyPI, wheel, sdist и pip.
- [ ] 03. Понимаю venv и физическое действие активации.
- [ ] 04. Различаю прямые/транзитивные зависимости, requirements и lock.
- [ ] 05. Читаю pyproject.toml, metadata и build-system.
- [ ] 06. Собираю wheel, проверяю metadata, entry points и ресурсы.
- [ ] 07. Понимаю функции uv и Poetry, знаю их место среди инструментов.
- [ ] 08. Управляю Python и изолированно запускаю утилиты.
- [ ] 09. Выбираю source, wheelhouse, сервер, Docker и PyInstaller по задаче.
- [ ] 10. Могу создать, протестировать, собрать и доставить собственный проект.

# Часть IX. Фактический результат и источники

## 44. Проверенная среда

Дата лаборатории: 27.12.2026.

| Проверка | Итог |
|---|---|
| Linux | Debian GNU/Linux 13, x86_64 |
| Python | 3.12.16 и 3.13.5 |
| uv | 0.13.15 |
| Hatchling | 1.27.0 |
| Click/Rich | 8.5.1 / 14.3.4 |
| pytest/Ruff/mypy | 9.2.0 / 0.17.8 / 1.20.2 |
| Lock | 17 records |
| Linux dev environment | 16 пакетов |
| Ruff check | All checks passed |
| Ruff format | Все 7 .py-файлов отформатированы |
| mypy strict | No issues in 4 source files |
| Python 3.12.16 | 22 passed |
| Распакованный ZIP, Python 3.13.5 | 22 passed |
| Build | wheel и sdist собраны |
| twine check | Оба PASSED без warnings |
| ZIP | 13 файлов, проверка CRC успешна |
| Wheelhouse installation | Checksums OK, pip check passed |
| Installed wheel CLI | 11000; запуск через python -m подтверждён |
| sdist / uvx на 3.13 | Оба успешны |
| Separate smoke test | Smoke test passed |

SHA-256 готового source ZIP:
```text
e8223ad2fc452d0635766d6e98349f4a649f779955a8c040b57d2f7dfb55751e
```

Отдельная копия на 3.13.5 запущена из того же ZIP, который отдаётся вместе с конспектом.

Ограничения:
- Проверка получателя — отдельные каталоги и venv на той же Linux-машине, а не отдельная физическая ОС.
- Не тестировались Windows, macOS и альтернативные реализации Python.
- Установка wheelhouse проверена без обращения к package index, но физическая сеть не отключалась; Python, pip, пакеты подготовлены заранее.
- Не проводились PyPI/TestPyPI upload, регистрация имени, CI на внешнем сервисе, Docker/PyInstaller для текущего CLI. Это не требуется для выбранного способа доставки.
- Лицензия для публичной публикации не назначена.
- Отдельные вариации команд и задания с намеренным повреждением lock/package data предназначены для самостоятельного эксперимента. Основной успешный цикл проверен целиком.

## 45. Официальные материалы

- [Python: Import system](https://docs.python.org/3/reference/import.html)
- [Python: venv](https://docs.python.org/3/library/venv.html)
- [Python: importlib.resources](https://docs.python.org/3/library/importlib.resources.html)
- [Python: csv](https://docs.python.org/3/library/csv.html)
- [Python Packaging User Guide](https://packaging.python.org/en/latest/)
- [PyPA: Entry points](https://packaging.python.org/en/latest/specifications/entry-points/)
- [uv: Creating projects](https://docs.astral.sh/uv/concepts/projects/init/)
- [uv: Configuring projects](https://docs.astral.sh/uv/concepts/projects/config/)
- [uv: Locking and syncing](https://docs.astral.sh/uv/concepts/projects/sync/)
- [uv: Build and publish](https://docs.astral.sh/uv/guides/package/)
- [uv: CLI reference](https://docs.astral.sh/uv/reference/cli/)
- [Hatch: build](https://hatch.pypa.io/latest/build/)
- [pytest: Good integration practices](https://docs.pytest.org/en/stable/explanation/goodpractices.html)
- [Ruff: Configuration](https://docs.astral.sh/ruff/configuration/)
- [mypy: Config file](https://mypy.readthedocs.io/en/stable/config_file.html)
- [pip: Secure installs](https://pip.pypa.io/en/stable/topics/secure-installs/)

## 46. Завершение курса

> [!success] Мы прошли весь путь
> Исполняемый Python → система импорта → module objects → package → distribution → зависимости → виртуальные окружения → lock → metadata → build backend → wheel → installer → работающая CLI у получателя.
>
> Теперь это не разрозненные команды. Каждый объект имеет чёткую роль в жизненном цикле Python-проекта.

Вернуться к [[00_Python_Engineering_Roadmap|карте курса]].

Дальнейший модуль по отдельному запросу: **pytest, Ruff, mypy и CI/CD** — устройство тестового процесса, fixtures, mocks, coverage, lint rules, статическая типизация и автоматизация проверки и выпуска. В итоговом проекте эти инструменты уже применены как часть engineering workflow, но мы не разбирали их полный инструментарий.
