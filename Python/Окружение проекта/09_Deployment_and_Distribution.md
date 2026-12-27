---
title: "09. Доставка и развёртывание Python-проектов"
aliases:
  - Python deployment
  - Python distribution
  - Docker, server, wheel, PyInstaller
tags:
  - python
  - python-engineering
  - packaging
  - deployment
  - docker
  - pyinstaller
stage: 9
---

# 09. Доставка и развёртывание Python-проектов

> [!abstract] Место в курсе
> - [[00_Python_Engineering_Roadmap|Карта курса]]
> - [[08_Python_Versions_and_Tools|Предыдущий этап: версии Python и CLI-утилиты]]
> - [[10_Capstone_Project|Следующий этап: итоговый проект]]
>
> До этого момента мы разбирали, как Python запускает код, как загружаются модули, как выбираются зависимости, что такое venv, pyproject.toml, wheel и менеджеры проектов.
>
> Теперь цель другая: **код должен работать за пределами нашей машины**. Надо выбрать, какие артефакты передать, кто устанавливает зависимости и где будет исполняться программа.

# Часть I. Что именно мы доставляем

## 1. Разница между разработкой, сборкой, доставкой и исполнением

```mermaid
flowchart LR
    A["Исходный код"] --> B["Build"]
    B --> C["Артефакт"]
    C --> D["Передача / Registry"]
    D --> E["Install / Deploy"]
    E --> F["Запущенный процесс"]
```

| Этап | Что происходит | Пример |
|---|---|---|
| Development | Изменяем исходный код и проверяем поведение | Python, редактор, тесты |
| Resolve | Определяем согласованные зависимости | uv lock |
| Build | Формируем артефакт с известным содержимым | uv build, docker build, PyInstaller |
| Distribution | Передаём артефакт получателю | архив, индекс, registry |
| Installation | Размещаем файлы и зависимости на целевой машине | pip install, uv sync, docker load |
| Deployment | Создаём рабочую конфигурацию приложения на целевой инфраструктуре | systemd, Docker Compose |
| Runtime | Реально исполняется программа | Python-процесс, контейнер |
| Operations | Поддерживаем работающий процесс | логи, healthcheck, перезапуск, мониторинг |

Build не равен deploy. Успешное создание wheel не запускает сервер. Успешная сборка Docker-образа не создаёт запущенный контейнер. Установка CLI не делает его постоянно работающей службой.

## 2. Пять распространённых способов доставки

```mermaid
flowchart TD
    P["Один Python-проект"] --> S["Исходники + lock"]
    P --> W["Wheel / sdist"]
    P --> D["Docker image"]
    P --> F["Executable bundle"]
    P --> R["Server deployment"]
    S --> S1["Получатель устанавливает Python и зависимости"]
    W --> W1["Получатель устанавливает distribution"]
    D --> D1["Получатель запускает контейнер"]
    F --> F1["Получатель запускает бинарный файл"]
    R --> R1["Получатель обращается по сети"]
```

| Способ | Что передаём | Кто обеспечивает Python? | Для кого |
|---|---|---|---|
| Исходники | Код, декларации, lock | Получатель | Разработчики, CI |
| Wheel | Устанавливаемый пакет | Получатель | Python-проекты, CLI |
| Wheelhouse | Wheel проекта + wheels зависимостей | Получатель | Серверы с ограниченной сетью |
| Docker image | Слои файловой системы и runtime-конфигурация | Внутри образа | Серверы, сервисы, одинаковая среда |
| PyInstaller | Бинарный launcher и Python-компоненты | В комплекте | Конечный пользователь CLI/desktop |
| Сервер / SaaS | URL / API, а не исполняемый файл | В серверном окружении | Клиенты сервиса |

Сервер — это место и модель исполнения, а не отдельный формат артефакта. На сервер можно доставить wheel, исходники или Docker-образ.

## 3. Почему нельзя отправить папку .venv как универсальную программу

В виртуальном окружении:

```text
.venv/
├── bin/
│   ├── python -> /path/to/base/python
│   └── delivery-quote
├── lib/python3.12/site-packages/
└── pyvenv.cfg
```

В обычном Linux-venv:
- Часто есть ссылки на внешнюю базовую установку.
- В console script встречается абсолютная shebang.
- Стандартная библиотека берётся из базовой установки.
- Нативные расширения привязаны к архитектуре и ABI.
- Отдельные пакеты зависят от внешних динамических библиотек.

Перенос venv между произвольными машинами не является надёжным форматом доставки.

> [!note] Почему в Docker multi-stage всё же копируют .venv
> Это контролируемый перенос между стадиями с одинаковой базовой системой, ABI, архитектурой и абсолютным путём окружения. Именно эти условия обеспечивают переносимость в рамках образа. Копирование .venv с ноутбука в произвольный Linux-образ — другое действие.

## 4. Воспроизводимость имеет несколько измерений

| Что фиксируем | Для чего |
|---|---|
| Commit / исходный код | Одинаковая логика |
| Python version | Совместимый интерпретатор |
| Lock-файл | Согласованный граф зависимостей |
| Build backend и build deps | Среда сборки |
| Платформа и архитектура | Совместимые нативные компоненты |
| Базовый image digest | Известная версия файловой системы образа |
| Хеш готового артефакта | Точное содержимое выпуска |
| Runtime configuration | Среда эксплуатации |
| Миграции и данные | Совместимость состояния |

`requires-python = ">=3.12,<3.14"` заявляет диапазон поддержки. `.python-version = 3.12` выбирает ветку. `uv.lock` задаёт разрешённые зависимости с учётом платформ и версий.

Это ещё не гарантия побайтово одинакового wheel, бинарника или image. На байты сборки могут влиять даты, версии build backend, сборочные инструменты, внешние библиотеки и порядок файлов.

Если нужна побайтовая идентичность выпуска, сохраняем **сам артефакт** с его checksum и выдаём его получателям, а не пересобираем отдельно на каждой машине.

# Часть II. Один проект для всех экспериментов

## 5. Идея лаборатории

Сделаем расчёт стоимости позиции: количество × цена за единицу в условных минимальных денежных единицах. Никаких внешних сервисов и реальных валютных правил; это учебная арифметическая модель.

Для одного кода будут два интерфейса:
- CLI: `delivery-quote 3 1250`.
- HTTP API: `GET /quote?qty=3&unit_price=1250`.

Оба вызывают одну функцию quote. Пакет также содержит JSON-ресурс, чтобы проверить, действительно ли упаковка переносит не только .py-файлы.

> [!example] Среда
> Linux и Bash. Python 3.12, uv. Для HTTP-проверок curl. Для PyInstaller нужны поддерживаемая ОС и системные компоненты, перечисленные в документации. Docker-часть требует отдельной машины с работающим Docker Engine.

Создай новый временный каталог. Все пути в этой главе относительны переменной LAB. Команды запускай в отдельном Bash или одном терминале, сохраняя переменные:

```bash
LAB="$(mktemp -d)"
export LAB
export UV_CACHE_DIR="$LAB/cache"

mkdir -p "$LAB/project/src/delivery_demo/data"
cd "$LAB/project"

uv --version
uv python pin 3.12
```

Если нужного Python нет, uv может установить его при дальнейшей работе. Проверенная конфигурация лаборатории — CPython 3.12.16, uv 0.13.15.

## 6. Структура проекта

```text
project/
├── .python-version
├── pyproject.toml
├── README.md
├── freeze.py
└── src/
    └── delivery_demo/
        ├── __init__.py
        ├── core.py
        ├── cli.py
        ├── api.py
        └── data/
            └── metadata.json
```

Код ниже нужно сохранить в указанные файлы. Если работаешь через редактор — просто создай их вручную.

### 6.1. pyproject.toml

```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "delivery-demo"
version = "0.1.0"
requires-python = ">=3.12,<3.14"
dependencies = ["click>=8.1,<9"]

[project.optional-dependencies]
server = ["fastapi>=0.115,<1", "uvicorn>=0.30,<1"]

[project.scripts]
delivery-quote = "delivery_demo.cli:main"

[dependency-groups]
build-exe = ["pyinstaller>=6,<7"]

[tool.setuptools.packages.find]
where = ["src"]

[tool.setuptools.package-data]
delivery_demo = ["data/*.json"]
```

Разделение зависимостей здесь осмысленное:
- click — runtime CLI.
- extra server — дополнительные runtime-зависимости для API.
- build-exe — группа инструментов сборки самостоятельного CLI-бинарника.
- setuptools — build backend; это не runtime-зависимость приложения.

Нам не надо тянуть FastAPI в каждый CLI-бинарник и PyInstaller в серверный образ.

Для реального публичного выпуска дополнительно заполнить description, readme, авторство, лицензию и другие подходящие метаданные; пример оставлен минимальным, чтобы увидеть их влияние при проверке dist.

### 6.2. src/delivery_demo/__init__.py

```python
"""Delivery course example."""
```

### 6.3. src/delivery_demo/core.py

```python
import json
from importlib.resources import files


def quote(qty: int, unit_price: int) -> dict[str, int | str]:
    if qty < 1 or unit_price < 0:
        raise ValueError("qty must be positive and unit_price non-negative")

    metadata = json.loads(
        files("delivery_demo")
        .joinpath("data", "metadata.json")
        .read_text(encoding="utf-8")
    )

    return {
        "qty": qty,
        "unit_price": unit_price,
        "total": qty * unit_price,
        "unit": metadata["unit"],
    }
```

Не используем путь вида `open("src/delivery_demo/data/metadata.json")`.

Почему? В директории разработчика такой путь существует. В установленном wheel исходная папка src уже не является рабочей директорией, а в PyInstaller ресурсы размещаются по правилам bundle.

`importlib.resources` предназначен для доступа к ресурсам пакета. Но он не создаёт ресурс из воздуха: файл должен реально попасть в wheel или bundle.

### 6.4. src/delivery_demo/data/metadata.json

```json
{"unit": "minor-units"}
```

### 6.5. src/delivery_demo/cli.py

```python
import json
import click

from .core import quote


@click.command()
@click.argument("qty", type=click.IntRange(min=1))
@click.argument("unit_price", type=click.IntRange(min=0))
def main(qty: int, unit_price: int) -> None:
    click.echo(json.dumps(quote(qty, unit_price)))
```

Click выполняет разбор аргументов, проверяет их диапазон, вызывает main. Entry point из pyproject.toml создаёт команду delivery-quote при установке пакета.

### 6.6. src/delivery_demo/api.py

```python
from fastapi import FastAPI, Query

from .core import quote

app = FastAPI()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/quote")
def get_quote(
    qty: int = Query(ge=1),
    unit_price: int = Query(ge=0),
):
    return quote(qty, unit_price)
```

FastAPI проверяет HTTP-вход до вызова функции. `/health` в учебном проекте сообщает только доступность процесса и приложения; он не проверяет никаких внешних зависимостей, которых здесь нет.

### 6.7. freeze.py

```python
from delivery_demo.cli import main

if __name__ == "__main__":
    main()
```

Это входной скрипт для PyInstaller. Не передаём напрямую cli.py, где есть относительный импорт, как если бы это был самостоятельный модуль вне пакета.

### 6.8. README.md

```markdown
# Delivery demo

Run: delivery-quote 3 1250
```

## 7. Проверка разработки до сборки

```bash
cd "$LAB/project"
uv lock
uv sync --locked --no-default-groups --extra server
uv run --locked --no-sync delivery-quote 3 1250
```

Фактический результат:

```json
{"qty": 3, "unit_price": 1250, "total": 3750, "unit": "minor-units"}
```

Посмотри дерево:

```bash
uv tree --locked
uv pip list
cat .venv/pyvenv.cfg
```

В проверке граф uv.lock содержал 23 разрешённых пакета по всем выбранным условиям, extra и группам. При sync с extra server без build-exe установилось 15 пакетов, включая delivery-demo.

Проверка ошибочного ввода:

```bash
uv run --locked --no-sync delivery-quote 0 1250
echo $?
```

Ожидаем: ошибка Click о том, что qty должен быть не меньше 1; код завершения 2. Если используется shell с set -e, команда остановит текущий скрипт, поэтому проверяй ожидаемую ошибку отдельно.

> [!important] Контракт поведения
> Для всех способов доставки при корректном входе ожидаем одинаковые значения qty=3, unit_price=1250, total=3750 и unit=minor-units. JSON может отличаться пробелами. Это проверка результата, а не идентичности байтов всех артефактов.

# Часть III. Доставка исходного кода

## 8. Когда стоит передавать source project

Исходники — самый прозрачный вариант для:
- Совместной разработки.
- Проектов, которые получатель будет модифицировать.
- CI, которое самостоятельно собирает артефакты.
- Внутренних сервисов, когда сервер собирается из git commit.

Передаём:
- src, тесты, README.
- pyproject.toml.
- uv.lock.
- .python-version.
- Необходимые файлы конфигурации и сборки.
- Инструкцию запуска.

Не передаём:
- .venv, кеши.
- .env с секретами.
- Данные разработчика, локальные ключи или токены.
- Абсолютные пути с машины автора.
- Локальные IDE-настройки, не нужные для исполнения.

### 8.1. .gitignore

```gitignore
.venv/
__pycache__/
*.py[cod]
*.egg-info/
build/
dist/
.env
.env.*
!.env.example
.pytest_cache/
.ruff_cache/
```

pyproject.toml, uv.lock и .python-version в этом проекте, наоборот, должны быть частью передаваемого кода.

## 9. Создаём source archive и чистого получателя

```bash
cd "$LAB/project"
tar -czf "$LAB/source.tar.gz"     pyproject.toml uv.lock .python-version README.md     src/delivery_demo freeze.py

tar -tzf "$LAB/source.tar.gz"
```

Используем явный список файлов, чтобы не захватить .venv и кеши. На реальном репозитории другой вариант — `git archive --format=tar.gz -o release.tar.gz COMMIT`, который экспортирует tracked-файлы выбранного commit. Не включённые в commit новые файлы в такую сборку не попадут.

Получатель:

```bash
mkdir -p "$LAB/recipient-src"
tar -xzf "$LAB/source.tar.gz" -C "$LAB/recipient-src"
cd "$LAB/recipient-src"

uv sync --locked --no-default-groups --no-editable
.venv/bin/delivery-quote 3 1250
.venv/bin/python -c 'import delivery_demo; print(delivery_demo.__file__)'
```

В проверке получатель получил:
```text
Installed 2 packages
 + click==8.5.1
 + delivery-demo==0.1.0
{"qty": 3, "unit_price": 1250, "total": 3750, "unit": "minor-units"}
LAB/recipient-src/.venv/lib/python3.12/site-packages/delivery_demo/__init__.py
```

LAB обозначает фактический абсолютный путь. Исходный проект и получатель используют разные venv.

`--no-editable` устанавливает проект обычным способом. Импорт идёт из site-packages, а не из исходного src благодаря editable-установке.

### 9.1. Почему используем --locked

| Команда | Поведение |
|---|---|
| uv sync | Разрешает/обновляет lock при необходимости и синхронизирует |
| uv sync --locked | Проверяет актуальность lock, не разрешает его менять; при несоответствии ошибка |
| uv sync --frozen | Использует существующий lock без проверки его соответствия декларации |
| uv run --no-sync | Запускает без синхронизации окружения |

Получателю нужен зафиксированный релиз. Если кто-то изменил зависимости в pyproject.toml после создания uv.lock — это повод исправить релиз на стороне автора, а не тихо переписывать lock на сервере.

### 9.2. Чистота эксперимента

В этой проверке использована отдельная папка и отдельное venv на той же Linux-машине, а не другая физическая машина. Общий кеш uv оставался доступен. Это подтверждает отсутствие зависимости от исходного venv, но не является полным тестом на другой ОС.

# Часть IV. Доставка через wheel и sdist

## 10. Что становится артефактом

```bash
cd "$LAB/project"
uv build
ls -lh dist
```

Получаем:

```text
delivery_demo-0.1.0-py3-none-any.whl
delivery_demo-0.1.0.tar.gz
```

В проверке размер wheel — 2 875 байт, sdist — 1 983 байта. Это артефакты маленького учебного проекта; размер не включает Python и Click.

| Артефакт | Содержимое | Что нужно получателю |
|---|---|---|
| Wheel | Готовые устанавливаемые файлы + metadata | Совместимый Python и installer |
| sdist | Исходники для сборки distribution | Python, build backend и необходимые build deps |
| Source archive | Рабочий проект + выбранные файлы релиза | Описанный в проекте менеджер и среда |

sdist — это стандартный distribution-формат, не обязательно полный git-проект. Например, наш специальный freeze.py предназначен для отдельного процесса сборки бинарника; он не нужен при установке wheel и не был автоматически включён в проверенный sdist.

### 10.1. Посмотреть wheel без установки

```bash
WHEEL="$LAB/project/dist/delivery_demo-0.1.0-py3-none-any.whl"
export WHEEL

python3 -m zipfile -l "$WHEEL"
```

Внутри:
```text
delivery_demo/__init__.py
delivery_demo/api.py
delivery_demo/cli.py
delivery_demo/core.py
delivery_demo/data/metadata.json
delivery_demo-0.1.0.dist-info/METADATA
delivery_demo-0.1.0.dist-info/WHEEL
delivery_demo-0.1.0.dist-info/entry_points.txt
delivery_demo-0.1.0.dist-info/RECORD
```

```bash
python3 - <<'PY'
import os
from zipfile import ZipFile

with ZipFile(os.environ["WHEEL"]) as z:
    for name in ("METADATA", "entry_points.txt", "WHEEL"):
        path = "delivery_demo-0.1.0.dist-info/" + name
        print("==", name, "==")
        print(z.read(path).decode())
PY
```

Проверяй Requires-Dist, Requires-Python, Provides-Extra и console_scripts.

### 10.2. Чего wheel не содержит

- Отдельный CPython.
- Уже установленный граф транзитивных зависимостей.
- Полное окружение автора.
- uv.lock как обязательный для pip файл.
- Операционную систему и системные библиотеки.

Wheel содержит metadata с требованиями. Установщик выбирает совместимые зависимости. Для воспроизводимой доставки приложения вместе с wheel передаём отдельно зафиксированный набор зависимостей.

## 11. Установка wheel получателем

Простейшая установка с доступом к package index:

```bash
cd "$LAB"
uv venv --python 3.12 "$LAB/wheel-online"
uv pip install --python "$LAB/wheel-online/bin/python" "$WHEEL"
"$LAB/wheel-online/bin/delivery-quote" 3 1250
```

Это установка с разрешением зависимостей из metadata, а не применение uv.lock автора.

Когда нужен API-вариант, стандартная синтаксическая форма требования — wheel с extra server:

```bash
# Для pip требуется установленный внутри venv pip
uv venv --seed --python 3.12 "$LAB/wheel-server-online"
"$LAB/wheel-server-online/bin/python" -m pip install "${WHEEL}[server]"
```

В зафиксированном серверном варианте ниже будем сначала устанавливать зависимости из экспортированного lock, затем сам wheel через --no-deps.

### 11.1. Установка sdist

```bash
uv venv --python 3.12 "$LAB/recipient-sdist"
uv pip install --python "$LAB/recipient-sdist/bin/python"   "$LAB/project/dist/delivery_demo-0.1.0.tar.gz"

"$LAB/recipient-sdist/bin/delivery-quote" 3 1250
```

Проверка прошла. uv построил wheel из sdist, затем установил delivery-demo и Click.

Это демонстрирует смысл build frontend: sdist не просто копируется в site-packages. Для него сначала создаётся устанавливаемый артефакт. Необходимые build-зависимости должны быть доступны.

## 12. Экспорт зависимостей в переносимый список

У получателя не всегда установлен uv. В таком случае экспортируем разрешённый набор в формат, понимаемый pip.

```bash
cd "$LAB/project"

uv export --locked --no-default-groups --no-emit-project     --format requirements-txt     --output-file "$LAB/requirements-cli.txt"

uv export --locked --no-default-groups --no-emit-project     --extra server     --format requirements-txt     --output-file "$LAB/requirements-server.txt"
```

Флаги:
- --locked — проверяем актуальность lock.
- --no-default-groups — не устанавливаем инструменты разработки по умолчанию.
- --no-emit-project — не помещаем сам текущий проект в список.
- --extra server — включаем серверное окружение.
- --format requirements-txt — получатель может использовать pip или uv pip.
- --output-file — сохраняем результат как отдельный артефакт.

uv export по умолчанию включает хеши, если их можно экспортировать для требований данного проекта.

```bash
cat "$LAB/requirements-cli.txt"
head -20 "$LAB/requirements-server.txt"
```

В проверке:
```text
click==8.5.1 \
    --hash=sha256:... \
    --hash=sha256:...
```

Многоточия здесь только для пояснения. Используем фактически сгенерированные хеши, а не копируем условный пример в файл.

### 12.1. Почему разделены зависимости CLI и сервера

У пользователя CLI нет причины устанавливать FastAPI, Starlette и Pydantic. У сервера нет причины устанавливать PyInstaller.

Эта граница отражает то, что реально нужно на этапе исполнения, а не весь набор библиотек, с которыми работает разработчик.

## 13. Wheelhouse — доставка без обращения к PyPI при установке

Wheel одного проекта не хранит Click. Если сервер получателя закрыт от интернета, pip не сможет скачать зависимость.

Создаём wheelhouse — каталог с wheel всех необходимых distribution.

```mermaid
flowchart TD
    A["uv.lock"] --> B["requirements-cli.txt + hashes"]
    B --> C["pip download"]
    C --> D["wheelhouse: dependency wheels"]
    E["uv build"] --> D
    D --> F["Архив для получателя"]
    F --> G["pip --no-index --find-links"]
    G --> H["Установленный CLI"]
```

### 13.1. Автор скачивает wheels

```bash
mkdir -p "$LAB/wheelhouse"
python3 -m pip download     --only-binary=:all:     --require-hashes     -r "$LAB/requirements-cli.txt"     -d "$LAB/wheelhouse"

cp "$WHEEL" "$LAB/wheelhouse/"
ls -l "$LAB/wheelhouse"
```

Нужен pip у выбранного Python автора. Если его нет — используй отдельное окружение с pip, а не устанавливай pip глобально в системный Python.

В проверке:
```text
click-8.5.1-py3-none-any.whl
delivery_demo-0.1.0-py3-none-any.whl
```

--only-binary=:all: заставляет выбирать wheels, исключает сборку sdist. Если для целевой платформы wheel отсутствует, команда завершится ошибкой. Тогда нужно организовать корректную сборку wheel именно для этой платформы или изменить стратегию доставки.

### 13.2. Проверяем hashes

```bash
(
    cd "$LAB/wheelhouse"
    sha256sum *.whl > SHA256SUMS
    sha256sum -c SHA256SUMS
)
```

Фактический вывод:
```text
click-8.5.1-py3-none-any.whl: OK
delivery_demo-0.1.0-py3-none-any.whl: OK
```

Два уровня:
- В requirements файле хеши защищают зафиксированный выбор зависимостей.
- SHA256SUMS покрывает конкретные передаваемые файлы, включая wheel самого проекта.

Checksum подтверждает соответствие ожидаемому содержимому. Если злоумышленник может заменить и артефакт, и список хешей, сам по себе checksum не удостоверяет автора. Передавай манифест по аутентифицированному каналу, при необходимости используй подпись артефакта.

### 13.3. Получатель устанавливает без package index

Сначала получателю нужен Python с работоспособным pip. В лаборатории использован отдельный venv, созданный через uv --seed.

```bash
uv venv --seed --python 3.12 "$LAB/recipient-wheel"

cd "$LAB"
(
    cd wheelhouse
    sha256sum -c SHA256SUMS
)

"$LAB/recipient-wheel/bin/python" -m pip install     --no-index     --find-links="$LAB/wheelhouse"     --require-hashes     -r "$LAB/requirements-cli.txt"

"$LAB/recipient-wheel/bin/python" -m pip install     --no-index     --no-deps     "$LAB/wheelhouse/delivery_demo-0.1.0-py3-none-any.whl"

"$LAB/recipient-wheel/bin/python" -m pip check
"$LAB/recipient-wheel/bin/delivery-quote" 3 1250
```

Проверенный вывод:
```text
Looking in links: LAB/wheelhouse
Processing ./wheelhouse/click-8.5.1-py3-none-any.whl
Successfully installed click-8.5.1
Processing ./wheelhouse/delivery_demo-0.1.0-py3-none-any.whl
Successfully installed delivery-demo-0.1.0
No broken requirements found.
{"qty": 3, "unit_price": 1250, "total": 3750, "unit": "minor-units"}
```

Мы не разрешали зависимости wheel заново: установили зафиксированные requirements, затем сам проект с --no-deps.

> [!warning] Пределы автономности
> В проверке pip при установке wheel использовал только локальный wheelhouse. Но установка самого Python, seed pip и формирование wheelhouse происходили до этого и могут нуждаться в сети. Мы не имитировали физически отключённую сеть и не поставляем Python вместе с wheelhouse. Для полностью закрытого контура подготовь также базовый runtime и installer заранее. Кроме того, --no-index отключает package index, но не произвольные внешние URL, если такие требования внесены вручную; наш файл содержит обычные зафиксированные registry-зависимости.

### 13.4. Wheelhouse для другой платформы

Этот CLI — pure Python. Серверный extra в проверенной среде содержит pydantic-core с нативным расширением.

Для другой ОС/архитектуры:
- Формируй набор на целевой платформе или указывай совместимые platform/interpreter/ABI параметры pip download по документации.
- Проверяй соответствующие environment markers.
- Тестируй установку целиком на реальном target.
- Не считай wheels для linux-x86_64 автоматически пригодными для Windows или Linux ARM.

## 14. PyPI, приватный index и публикация

PyPI хранит distribution-артефакты. Он не запускает наше приложение.

```mermaid
flowchart LR
    A["Author uv build"] --> B["wheel / sdist"]
    B --> C["twine upload"]
    C --> D["Package index"]
    D --> E["pip install / uv pip install"]
    E --> F["site-packages"]
```

| Компонент | Роль |
|---|---|
| Build backend | Собрать distribution |
| twine | Проверить и передать артефакт в index |
| PyPI / private index | Хранить и выдавать дистрибутивы |
| pip / uv | Скачать, разрешить, установить |

Публичный PyPI подходит для открытой библиотеки или CLI, которую должны устанавливать пользователи Python. Для внутренних проектов — приватный индекс либо контролируемый wheelhouse.

### 14.1. Проверка артефакта перед публикацией

```bash
cd "$LAB/project"
uvx twine check dist/*
```

В проверке оба артефакта получили `PASSED with warnings`: отсутствовали long_description и long_description_content_type.

Минимальный pyproject в этой главе намеренно не заявил README как metadata. Для настоящего выпуска можно добавить в [project]:

```toml
description = "A demonstration CLI and HTTP application"
readme = "README.md"
```

Также оформляются подходящие лицензия, авторство и ссылки проекта. Затем пересобираем актуальный dist и повторно проверяем. Не публикуем учебный артефакт с произвольным публичным именем.

### 14.2. TestPyPI

Условная инструкция для собственного, уникального и подготовленного к публикации пакета:

```bash
uvx twine upload --repository testpypi dist/*
```

Перед выполнением:
1. Убедись, что имеешь права публиковать выбранное имя.
2. Создай токен в TestPyPI.
3. Используй аутентификацию по официальной инструкции, не сохраняй токен в git, Dockerfile или Markdown.
4. Публикуй только заранее проверенные файлы из чистого dist.

TestPyPI — отдельный индекс; там отсутствует часть зависимостей обычного PyPI. Не добавляй бездумно несколько конкурирующих индексов для одного имени. Установка собственного тестового пакета с --no-deps после отдельной установки проверенных зависимостей позволяет избежать такого смешения.

Реальная отправка ни на TestPyPI, ни на PyPI в лаборатории не выполнялась.

### 14.3. Версионирование релиза

Улучшили программу → новый commit → новая версия проекта → новый артефакт. Не используем один номер версии для произвольно меняющихся файлов.

Для пользователя package index привычны команды:

```bash
# Только если данный пакет действительно существует в доверенном индексе:
python -m pip install 'my-owned-package==0.1.0'
```

Для CLI, которую не хочется включать в зависимости проекта пользователя, пригодны pipx install и uv tool install.

# Часть V. Серверное развёртывание

## 15. Что подразумевается под «приложение работает на сервере»

Программа должна:
- Иметь установленные файлы и зависимости.
- Запускаться определённым интерпретатором.
- Слушать нужный сетевой адрес.
- Переживать завершение SSH-терминала.
- Иметь определённые права на файлы и переменные конфигурации.
- Запускаться заново после управляемого сбоя и перезагрузки.
- Предоставлять диагностику через логи и проверки доступности.

```mermaid
flowchart LR
    U["Client / browser"] --> H["HTTP / HTTPS"]
    H --> R["Reverse proxy"]
    R --> S["ASGI server: Uvicorn"]
    S --> A["FastAPI app"]
    A --> C["core.quote"]
    M["systemd / container runtime"] --> S
```

FastAPI — приложение и web-фреймворк. Uvicorn — ASGI-сервер: слушает socket, обрабатывает HTTP и передаёт запросы приложению через интерфейс ASGI.

ASGI — договор между сервером и асинхронным Python-приложением. WSGI — другой интерфейс, применяемый традиционными синхронными web-приложениями. Не выбираем сервер только по названию фреймворка: учитываем его интерфейс.

## 16. Устанавливаем API как отдельный релиз

Из экспортированного набора серверных зависимостей:

```bash
cd "$LAB"
uv venv --python 3.12 "$LAB/recipient-server"

uv pip sync     --python "$LAB/recipient-server/bin/python"     --require-hashes "$LAB/requirements-server.txt"

uv pip install     --python "$LAB/recipient-server/bin/python"     --no-deps "$WHEEL"
```

Порядок важен: uv pip sync синхронизирует окружение с requirements-файлом. Если вызвать точный sync после установки wheel, который исключён из requirements, можно удалить сам проект. Поэтому wheel устанавливается после синхронизации зависимостей.

Проверка:

```bash
"$LAB/recipient-server/bin/python" -c 'import delivery_demo, fastapi, uvicorn; print(delivery_demo.__file__); print(fastapi.__version__); print(uvicorn.__version__)'
```

В проверке:
- FastAPI 0.169.0.
- Uvicorn 0.58.0.
- Импорт delivery_demo из recipient-server/lib/python3.12/site-packages.

Пути и patch-версии на твоей машине зависят от сохранённого lock.

## 17. Запуск HTTP-процесса и проверка запроса

Терминал A:

```bash
cd "$LAB"
"$LAB/recipient-server/bin/python" -m uvicorn     delivery_demo.api:app     --host 127.0.0.1     --port 18765
```

`delivery_demo.api:app` — импортировать модуль delivery_demo.api, получить в нём объект app.

Проверенный журнал:
```text
INFO: Started server process [...]
INFO: Waiting for application startup.
INFO: Application startup complete.
INFO: Uvicorn running on http://127.0.0.1:18765
```

Терминал B:

```bash
curl -i http://127.0.0.1:18765/health
curl -i 'http://127.0.0.1:18765/quote?qty=3&unit_price=1250'
curl -i 'http://127.0.0.1:18765/quote?qty=0&unit_price=1250'
```

Фактическое поведение:
```text
HTTP/1.1 200 OK
{"status":"ok"}

HTTP/1.1 200 OK
{"qty":3,"unit_price":1250,"total":3750,"unit":"minor-units"}

HTTP/1.1 422 Unprocessable Entity
{"detail":[...]}
```

Код 422 соответствует проваленной валидации query-параметра qty: передан 0 при ограничении ge=1.

Открыть документацию API в браузере на этой же машине:

```text
http://127.0.0.1:18765/docs
```

FastAPI формирует OpenAPI-документацию. Публикацию документации API в реальной системе согласовываем с требованиями доступа.

### 17.1. Socket, адрес и порт

```bash
ss -ltnp | grep 18765
```

В проверке было состояние LISTEN по адресу 127.0.0.1:18765. Часть диагностики netlink была ограничена правами среды.

| Адрес | Значение |
|---|---|
| 127.0.0.1 | IPv4 loopback, доступ с этой машины |
| 0.0.0.0 | Сервер привязывается ко всем локальным IPv4-интерфейсам |
| Конкретный LAN IP | Сервер привязывается к данному адресу интерфейса |
| Port 18765 | Номер TCP-порта процесса |

0.0.0.0 — адрес привязки, не адрес, который пользователь вводит как назначение HTTP-запроса. Для доступа извне используются адрес хоста, соответствующие маршруты и правила firewall.

Лабораторный HTTP-сервер слушает только localhost, не открыт в интернет.

### 17.2. Завершение

В терминале A нажми Ctrl+C. Uvicorn завершит работу. В проверке журнал содержал:

```text
Shutting down
Waiting for application shutdown.
Application shutdown complete.
Finished server process [...]
```

Серверный процесс остановился, его файловые артефакты остались. Deployment не отменяется автоматически при завершении процесса.

## 18. Как доставить на удалённый Linux-сервер

Вариант с wheel:
```mermaid
flowchart TD
    A["Локальная сборка"] --> B["wheel + requirements-server.txt + checksums"]
    B --> C["Проверенный канал передачи / SSH / private index"]
    C --> D["release directory на сервере"]
    D --> E["Создать venv на сервере"]
    E --> F["Установить locked dependencies и wheel"]
    F --> G["Supervisor запускает Uvicorn"]
```

Пример рабочего размещения от отдельного пользователя сервиса:

```text
/home/myuser/apps/delivery-demo/
├── releases/
│   ├── 0.1.0/
│   │   ├── .venv/
│   │   ├── delivery_demo-0.1.0-py3-none-any.whl
│   │   └── requirements-server.txt
│   └── 0.2.0/
└── current -> releases/0.1.0
```

Сначала переносим файлы для конкретной версии. Команда передачи через scp зависит от реального адреса собственного сервера и учётной записи. Учебный шаблон, где HOST и USER заменяются известными реквизитами:

```bash
# Только на разрешённый сервер, с заранее созданным каталогом релиза:
scp "$WHEEL" "$LAB/requirements-server.txt" \
    USER@HOST:apps/delivery-demo/releases/0.1.0/
```

На сервере:
```bash
cd "$HOME/apps/delivery-demo/releases/0.1.0"
uv venv --python 3.12 .venv
uv pip sync --python .venv/bin/python \
    --require-hashes requirements-server.txt
uv pip install --python .venv/bin/python --no-deps \
    ./delivery_demo-0.1.0-py3-none-any.whl

.venv/bin/delivery-quote 3 1250
```

Проверки подлинности, доступа к индексу и checksum выполняем до установки. Для закрытой сети переносим также серверный wheelhouse с wheels нужной платформы.

Символическая ссылка current создаётся после успешной проверки релиза. Не меняем путь фактически созданного venv: его shebang содержит собственные абсолютные пути. Смена указателя на новый каталог — это изменение выбора релиза, а не перемещение старого окружения.

## 19. systemd: почему процесс не должен зависеть от SSH

Один вариант:
```bash
python -m uvicorn ...
```

После завершения терминала и в зависимости от способа запуска этот процесс может завершиться; отсутствует постоянный контроль рестарта, окружения и журнала. Для длительно работающего API нужен менеджер служб.

На Linux с systemd можно использовать service unit.

### 19.1. User service — пример для собственного сервера

Ниже вариант без root. Предполагаем, что release уже установлен и current указывает на него.

Создай `~/.config/systemd/user/delivery-demo.service`:

```ini
[Unit]
Description=Delivery demo API

[Service]
Type=simple
WorkingDirectory=%h/apps/delivery-demo/current
ExecStart=%h/apps/delivery-demo/current/.venv/bin/python -m uvicorn delivery_demo.api:app --host 127.0.0.1 --port 18765
Restart=on-failure
RestartSec=3
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=default.target
```

- Type=simple — сервис запускает процесс напрямую.
- WorkingDirectory — рабочая директория процесса.
- ExecStart — точная команда запуска, не требуется source activate.
- Restart=on-failure — повторный запуск после ошибочного завершения, с ограничениями менеджера.
- RestartSec — пауза перед попыткой перезапуска.
- Environment — обычная несекретная настройка.
- WantedBy — цель, к которой привязывается enabled unit.
- %h — домашний каталог пользователя systemd.

Проверь синтаксис и фактические пути:

```bash
systemd-analyze --user verify ~/.config/systemd/user/delivery-demo.service
```

На сервере с настроенной user session:

```bash
systemctl --user daemon-reload
systemctl --user enable --now delivery-demo.service
systemctl --user status delivery-demo.service
journalctl --user -u delivery-demo.service -f
```

Для прекращения работы и отключения запуска:

```bash
systemctl --user disable --now delivery-demo.service
```

Запуск user service после выхода пользователя зависит от конфигурации user manager и lingering. Для постоянно работающей production-системы это нужно согласовать с администратором либо использовать system service под выделенной непривилегированной учётной записью (User=, Group=).

Мы проверили `systemd-analyze verify` для тестового unit с реальными локальными путями. Запуск и enable службы не выполнялись: systemd не был PID 1 в проверочной среде.

## 20. Reverse proxy, HTTPS и конфигурация

Для публичного API обычно выносят TLS и внешнее подключение на reverse proxy. Uvicorn остаётся внутренним HTTP-сервером.

```text
Internet
    |
    | HTTPS :443
    v
Reverse proxy
    |
    | HTTP 127.0.0.1:18765
    v
Uvicorn / FastAPI
```

Пример **фрагмента** Nginx для уже настроенного TLS server block:

```nginx
location / {
    proxy_pass http://127.0.0.1:18765;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

Это не полный конфиг публичного production-сервера. Требуются домен, действующий TLS-сертификат, firewall, правила доверия proxy headers, контроль доступа, таймауты и лимиты запросов согласно требованиям приложения. Не доверяй заголовкам Forwarded/X-Forwarded-For от произвольных клиентов; Uvicorn и proxy настраиваются согласованно.

Для публичного запуска не требуется направлять интернет напрямую на порт Uvicorn, если reverse proxy уже принимает подключения.

### 20.1. Конфигурация вне кода

Для учебного CLI нет внешней конфигурации. В другом сервисе могут быть:
- URL базы данных.
- Имя окружения.
- Logging level.
- Лимиты.
- Секреты для авторизации.

Не вшивай секреты в wheel и не храни их в git. Передавай их разрешённым механизмом управления секретами целевой платформы. Для обычной несекретной конфигурации подходят environment variables. При использовании systemd для чувствительных данных рассмотри LoadCredential и другие подходящие механизмы с учётом версии systemd; секреты не должны попадать в журнал.

## 21. Релизы, откат и данные

Процесс обновления:
1. Создать отдельный каталог версии.
2. Установить зависимости и wheel.
3. Проверить smoke test.
4. Переключить current на новый релиз.
5. Перезапустить службу.
6. Проверить /health и основной сценарий.
7. Сохранить прошлый релиз для отката.

```mermaid
flowchart LR
    A["release 0.1.0"] --> B["current"]
    C["release 0.2.0"] --> D["smoke test"]
    D --> E["current = 0.2.0"]
    E --> F["restart + check"]
    F --> G{"Ошибка?"}
    G -->|Да| H["current = 0.1.0, restart"]
    G -->|Нет| I["Новый релиз работает"]
```

Откат к старому wheel или Docker-образу не обязательно откатывает базу данных. Если релиз изменил схему или формат состояния, требуется совместимая стратегия миграций и резервное копирование. Не уничтожаем старые данные при замене кода.

# Часть VI. Docker — доставка пользовательской среды

## 22. Docker image и контейнер — не одно и то же

```mermaid
flowchart LR
    D["Dockerfile + build context"] --> B["Build"]
    B --> I["Image: readonly layers + config"]
    I --> C1["Container A: process + writable layer"]
    I --> C2["Container B: process + writable layer"]
    I --> R["Registry"]
```

| Объект | Смысл |
|---|---|
| Dockerfile | Инструкции сборки |
| Build context | Набор файлов, доступных сборке |
| Image | Слои файловой системы и метаданные запуска |
| Container | Созданный runtime-экземпляр image |
| Registry | Хранение и доставка images |
| Volume | Хранилище вне writable layer конкретного контейнера |

Image не является полноценной запущенной VM. Он содержит user-space файлы, необходимые процессу. На Linux контейнеры используют ядро хоста, а контейнерный runtime организует процессы, mount/network/PID namespaces, cgroups и прочие механизмы изоляции.

На Windows/macOS Linux-контейнеры Docker Desktop запускаются с Linux-окружением через виртуализацию, а не непосредственно на несовместимом ядре хостовой ОС.

### 22.1. Сравнение venv и контейнера

| | venv | Docker container |
|---|---|---|
| Python | Опирается на базовый Python | Может содержать собственный Python внутри image |
| Python packages | Изолированы | Могут быть изолированы в image |
| ОС user-space | Хост | Image filesystem |
| Сеть, PID, mount | Обычно общие с хостом | Настраиваются контейнерным runtime |
| Kernel | Хост | Хостовое Linux-ядро для Linux-контейнеров |
| Упаковка | Не артефакт универсальной доставки | Image — формат передачи среды |
| Security | Не security sandbox | Граница изоляции зависит от настроек runtime |

Не стоит считать контейнер абсолютной защитой. Привилегированный контейнер, host networking или mount docker socket способны разрушить важные границы. В лаборатории такие опции не нужны.

## 23. Слои, кеш и адресация image

```text
Layer 0: Linux user-space образа
Layer 1: CPython, библиотеки базового образа
Layer 2: project runtime dependencies
Layer 3: наш Python-пакет
Image config: command, env, user, working dir
```

Каждый следующий слой содержит изменения файловой системы. Слои неизменяемы после создания. Контейнеру добавляется собственный writable layer при обычном запуске. Два контейнера одного image разделяют read-only слои, но не свой writable layer.

Удаление файла в более позднем слое не обязательно убирает его байты из более раннего слоя. Поэтому секреты нельзя сначала копировать в image, а затем удалять. Для сборки с приватным индексом используются build secrets и доверенный механизм аутентификации, а не ARG/ENV с токеном.

### 23.1. Почему порядок COPY важен

Если каждый раз сначала копировать весь код, а затем ставить зависимости, изменение одного .py-файла может инвалидировать слой установки.

Рациональный порядок:
1. COPY pyproject.toml uv.lock.
2. Установить runtime-зависимости.
3. COPY src и нужные файлы.
4. Установить проект.
5. Перенести только runtime-окружение в итоговый image.

Установка зависимостей и создание release становятся отдельными кешируемыми шагами.

## 24. Dockerfile для нашего приложения

> [!warning] Статус проверки
> В проверочной среде нет Docker/Podman. Dockerfile и команды ниже подготовлены по официальной документации Docker и uv; образ не собран и контейнер не запущен. Это отдельная лаборатория для твоей машины с доступным Docker Engine. Проверяй доступность указанных image tags и поддерживаемую архитектуру перед запуском.

Проверь:

```bash
docker version
docker info
docker compose version
```

Если клиент есть, но нет доступа к демону, не обходи права через неконтролируемое изменение docker.sock. Используй настроенный rootless Docker/штатный механизм доступа по инструкции ОС.

В проекте создай Dockerfile:

```dockerfile
# syntax=docker/dockerfile:1
FROM python:3.12-slim AS base

FROM base AS builder
COPY --from=ghcr.io/astral-sh/uv:0.13.15 /uv /usr/local/bin/uv

WORKDIR /app
ENV UV_PYTHON_DOWNLOADS=never \
    UV_LINK_MODE=copy

COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --python /usr/local/bin/python \
      --no-default-groups --extra server --no-install-project --no-editable

COPY README.md ./
COPY src ./src
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --python /usr/local/bin/python \
      --no-default-groups --extra server --no-editable

FROM base AS runtime
WORKDIR /app
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

COPY --from=builder /app/.venv /app/.venv
USER 10001:10001

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD ["/app/.venv/bin/python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2).close()"]

CMD ["/app/.venv/bin/python", "-m", "uvicorn", "delivery_demo.api:app", "--host", "0.0.0.0", "--port", "8000"]
```

### 24.1. Что делает каждая стадия

| Инструкция | Результат |
|---|---|
| FROM python:3.12-slim AS base | Базовая пользовательская среда с Python |
| FROM base AS builder | Временная сборочная стадия |
| COPY --from=... /uv | Копирует исполняемый uv из отдельного image |
| WORKDIR /app | Единый абсолютный рабочий каталог |
| UV_PYTHON_DOWNLOADS=never | Не скачиваем другой Python, используем системный image Python |
| COPY manifests | Кеш зависит от деклараций и lock |
| sync --no-install-project | Устанавливает серверные зависимости без текущего проекта |
| COPY src | Добавляет исходный код текущего проекта в builder |
| sync --no-editable | Устанавливает пакет как обычный, не editable |
| FROM base AS runtime | Новый слой от той же базовой системы |
| COPY .venv из builder | Перенос готового окружения по тому же пути |
| USER 10001:10001 | Запуск от числового непривилегированного UID/GID |
| EXPOSE | Метаданные о порте, не публикация наружу |
| HEALTHCHECK | Проверка доступности HTTP |
| CMD | Команда старта контейнера |

Runtime image не включает исходный каталог builder/src, uv или PyInstaller. Он содержит установленный delivery-demo с ресурсом и его серверные зависимости. Python и стандартная библиотека приходят из base.

UV_LINK_MODE=copy позволяет избежать проблем с hardlink между BuildKit cache mount и файловой системой image. Кеш mount ускоряет последующие сборки, но не становится частью финального image.

В этом простом проекте отсутствуют workspace member manifests, поэтому первая стадия может проверять lock через --locked. Для workspace при частичном копировании manifests подход отличается: официальная документация uv описывает --frozen на промежуточном шаге и --locked после копирования всех нужных файлов.

### 24.2. Почему multi-stage

Если в builder установлены компиляторы и заголовки для native wheels, они не обязаны оставаться в runtime. Но библиотеки, необходимые нативному расширению при исполнении, должны присутствовать в runtime. Копирование только .venv не магически переносит всё из /usr/lib.

Перед передачей образа проверяй рабочее приложение, не только успешный docker build.

### 24.3. .dockerignore

```dockerignore
.venv
.git
__pycache__
**/__pycache__
*.pyc
**/*.egg-info
build
dist
.pytest_cache
.ruff_cache
.env
.env.*
!.env.example
```

Контекст сборки не должен содержать локальный venv, кеши и секреты. Даже если Dockerfile явно не копирует их, лучше исключить их из build context.

## 25. Сборка и инспекция Docker image

```bash
cd "$LAB/project"
docker build -t delivery-api:0.1.0 .
```

- delivery-api — репозиторий/имя.
- 0.1.0 — локальный tag.
- . — build context текущей директории.

После успешной сборки:

```bash
docker image ls delivery-api
docker image inspect delivery-api:0.1.0
docker history delivery-api:0.1.0
```

Для компактного вывода:

```bash
docker image inspect --format '{{.Id}} {{.Os}}/{{.Architecture}} {{json .Config.Cmd}}' delivery-api:0.1.0
```

Ожидаем конфигурацию CMD с Uvicorn и портом 8000, платформу выбранной сборки. Точные size, image ID и digest будут известны только после реальной сборки; данных о них в лаборатории нет.

### 25.1. Tags и digest

```text
delivery-api:0.1.0
delivery-api:latest
registry.example/project/delivery-api@sha256:...
```

Tag — изменяемое имя. Digest ссылается на содержимое manifest (или image index в случае многоплатформенного image). Для строгой фиксации production-релиза используй проверенный digest и соответствующую целевую платформу.

В учебном Dockerfile используется понятный tag base image. Для production проверь и зафиксируй digest базового образа и образа с uv; планово обновляй их при выпуске патчей.

### 25.2. Как запустить CLI из того же image

Dockerfile использует CMD, не фиксированный ENTRYPOINT. Команда after image name заменит CMD:

```bash
docker run --rm delivery-api:0.1.0 \
    /app/.venv/bin/delivery-quote 3 1250
```

Ожидаем:
```json
{"qty": 3, "unit_price": 1250, "total": 3750, "unit": "minor-units"}
```

Это один image, два режима запуска. Но для CLI отдельный image с только CLI-зависимостями может быть компактнее.

## 26. Docker run, контейнерный процесс, сеть

```bash
docker run -d \
    --name delivery-demo-lab \
    -p 127.0.0.1:18766:8000 \
    delivery-api:0.1.0

docker ps
docker logs delivery-demo-lab
```

- -d — detached режим.
- --name — уникальное имя.
- -p HOST_IP:HOST_PORT:CONTAINER_PORT — публикация порта.
- 127.0.0.1:18766 — адрес и порт на хосте.
- 8000 — порт внутри контейнера.

```mermaid
flowchart LR
    A["curl host:127.0.0.1:18766"] --> B["Docker published port"]
    B --> C["Container port 8000"]
    C --> D["Uvicorn listening 0.0.0.0:8000"]
    D --> E["FastAPI"]
```

Приложение внутри контейнера слушает 0.0.0.0, иначе слушание только container loopback не обслуживает входящее соединение через docker port mapping. Но публикация хоста ограничена localhost, поэтому эксперимент не требует наружного доступа.

Проверки:
```bash
curl -fsS http://127.0.0.1:18766/health
curl -fsS 'http://127.0.0.1:18766/quote?qty=3&unit_price=1250'
docker inspect --format '{{.State.Status}} {{.State.Health.Status}}' delivery-demo-lab
```

Healthcheck работает по расписанию; сразу после запуска он может быть в состоянии starting. Статус unhealthy сам по себе не равен автоматическому рестарту Docker Engine: реакция зависит от выбранного оркестратора или внешнего механизма.

Инспекция процесса:
```bash
docker exec delivery-demo-lab /app/.venv/bin/python -c 'import os,sys; print(os.getuid(), os.getgid(), sys.executable, sys.prefix)'
```

Ожидаем 10001, 10001 и путь /app/.venv/bin/python.

### 26.1. CMD vs ENTRYPOINT

- CMD задаёт default command/args.
- ENTRYPOINT задаёт основной executable, которому CMD передаёт аргументы в соответствующей конфигурации.
- Команды после имени image в docker run переопределяют CMD; --entrypoint переопределяет ENTRYPOINT.
- Exec-form: JSON-массив, не shell-интерпретация.
- Shell-form: запускается через shell, что влияет на подстановки и сигналы.

Мы используем exec-form CMD. Uvicorn запускается непосредственно как основной процесс контейнера; ему передаётся сигнал остановки по правилам Docker.

### 26.2. Остановка и удаление

```bash
docker stop delivery-demo-lab
docker rm delivery-demo-lab
```

Stop останавливает процесс (по умолчанию с сигналом и таймаутом, после которого принудительное завершение при необходимости). rm удаляет объект контейнера и его writable layer. Image остаётся; запустить новый контейнер можно снова.

## 27. Хранение данных: writable layer, volume и bind mount

Наш API не хранит пользовательских данных. Но реальному сервису часто нужно состояние.

| Хранилище | Как устроено | Когда использовать |
|---|---|---|
| Writable layer | Изменения внутри конкретного контейнера | Временное состояние |
| Named volume | Docker-managed storage отдельно от контейнера | Данные с сохранением между контейнерами |
| Bind mount | Файл/папка хоста доступны по пути в контейнере | Конфигурация, dev source, контролируемый каталог |
| External storage | Отдельная БД/object storage | Состояние сервиса, резервное копирование |

Практика на Linux-container с Python image, отдельная от нашего API:

```bash
docker volume create delivery-course-data

docker run --rm \
  --mount type=volume,source=delivery-course-data,target=/data \
  python:3.12-slim \
  python -c 'from pathlib import Path; Path("/data/probe.txt").write_text("persistent\n")'

docker run --rm \
  --mount type=volume,source=delivery-course-data,target=/data \
  python:3.12-slim \
  python -c 'from pathlib import Path; print(Path("/data/probe.txt").read_text())'
```

Ожидаем persistent, хотя первый контейнер удалён через --rm. Эта демонстрационная команда использует default user базового Python-образа. В production-приложении с непривилегированным UID отдельно настраивай владельца и права на storage.

Удаление своего тестового volume после завершения:
```bash
docker volume rm delivery-course-data
```

Это удаляет записанные туда данные, а не только контейнер. Не удаляй незнакомые volumes и не применяй глобальный system prune ради лаборатории.

Bind mount может скрыть уже существующие файлы image в target path. Если монтировать хостовый project прямо в /app, можно скрыть /app/.venv внутри image. Поэтому в рабочем Dockerfile не монтируем локальный .venv.

## 28. Docker Compose

Compose описывает набор работающих сервисов, их сети, volumes и конфигурацию.

Создай compose.yaml:

```yaml
services:
  api:
    build:
      context: .
      dockerfile: Dockerfile
    image: delivery-api:0.1.0
    ports:
      - "127.0.0.1:18766:8000"
    restart: unless-stopped
```

Команды:
```bash
docker compose config
docker compose up -d --build
docker compose ps
docker compose logs api
curl -fsS 'http://127.0.0.1:18766/quote?qty=3&unit_price=1250'
docker compose down
```

Если предыдущий контейнер ещё занят на 18766, сначала останови только свой лабораторный контейнер. Две службы одновременно не могут занять одинаковую привязку порта.

В многосервисном приложении Compose создаёт сеть проекта; сервисы могут обращаться по DNS-имени другого сервиса. Например, контейнер api обращается к postgres по имени db и его внутреннему порту, если в Compose описан сервис db. 127.0.0.1 внутри api относится к самому api-контейнеру, а не к db и не к хосту.

`docker compose down` удаляет контейнеры и сети проекта; named volumes по умолчанию не удаляются. Не добавляй -v, если данные должны сохраниться.

## 29. Передача Docker image на другой хост

Два варианта.

### 29.1. Файл image

```bash
docker image save -o delivery-api-0.1.0.tar delivery-api:0.1.0
sha256sum delivery-api-0.1.0.tar > delivery-api-0.1.0.tar.sha256
```

На сервере с совместимым Docker:

```bash
sha256sum -c delivery-api-0.1.0.tar.sha256
docker image load -i delivery-api-0.1.0.tar
docker image ls delivery-api
docker run --rm delivery-api:0.1.0 /app/.venv/bin/delivery-quote 3 1250
```

Сохранённый image не является backup volume и не содержит текущее состояние writable layer запущенного контейнера. Не путай docker image save/load и docker container export/import.

### 29.2. Registry

На авторской машине для собственного registry:
```bash
# Шаблон: заменить registry.example на свой реально настроенный registry
docker tag delivery-api:0.1.0 registry.example/myproject/delivery-api:0.1.0
docker push registry.example/myproject/delivery-api:0.1.0
```

На целевой машине:
```bash
docker pull registry.example/myproject/delivery-api:0.1.0
```

Не запускай пример push до настройки реального registry, прав доступа и аутентификации. Вместо tag при развёртывании конкретного релиза зафиксируй проверенный digest.

Многоплатформенный image собирают для выбранных платформ через Buildx. Нативные Python wheels должны соответствовать платформе каждой стадии сборки. Эмуляция имеет ограничения; тестируй на реальных целевых архитектурах.

# Часть VII. Самостоятельный исполняемый файл: PyInstaller

## 30. Когда нужен PyInstaller

Если получатель хочет запустить CLI или desktop-программу, но не хочет самостоятельно ставить Python и библиотеки, можно собрать executable bundle.

PyInstaller:
- Анализирует импортируемые модули.
- Собирает Python-модули, runtime и нужные бинарные компоненты.
- Добавляет bootloader.
- Упаковывает файлы в каталог или в один самораспаковывающийся файл.

Это не тот же процесс, что компиляция всей логики Python в машинный код. Python-код в bundle работает с упакованным интерпретатором. PyInstaller не предназначен для защиты исходного кода от анализирующего его получателя.

```mermaid
flowchart TD
    E["freeze.py"] --> A["Analysis: imports + hooks"]
    A --> B["Python bytecode/modules"]
    A --> C["Native libraries + data"]
    B --> P["Package/archive"]
    C --> P
    P --> L["Bootloader"]
    L --> X["onedir / onefile"]
```

## 31. Подготовка сборочного окружения

```bash
cd "$LAB/project"
uv sync --locked --no-default-groups --group build-exe
uv run --locked --no-sync pyinstaller --version
```

Это окружение содержит CLI-зависимости и PyInstaller. Server extra не выбран, потому что наша самостоятельная программа — CLI, а не HTTP API.

Используем отдельный build output, не смешивая bin и wheel в dist:

```bash
export PYINSTALLER_CONFIG_DIR="$LAB/pyinstaller-cache"
```

## 32. onedir: сначала собираем каталог

```bash
uv run --locked --no-sync pyinstaller \
    --noconfirm \
    --clean \
    --onedir \
    --name delivery-quote-dir \
    --collect-data delivery_demo \
    --distpath "$LAB/executables" \
    --workpath "$LAB/pyi-work" \
    --specpath "$LAB" \
    freeze.py
```

- --onedir — каталог приложения.
- --name — имя output.
- --collect-data delivery_demo — для нашего JSON package resource.
- --distpath — куда поместить готовые артефакты.
- --workpath — временные build-файлы.
- --specpath — куда сохранить .spec.
- --clean — очистка сборочного кеша PyInstaller.
- --noconfirm — разрешение перезаписи собственных результатов сборки. Используем в отдельном LAB, не указываем рабочий каталог чужого проекта.

В каталоге сборки:
```text
executables/
└── delivery-quote-dir/
    ├── delivery-quote-dir
    └── _internal/
        ├── ...
        └── delivery_demo/
            └── data/
                └── metadata.json
```

Имя _internal и детали размещения — поведение современных PyInstaller, а не обещание для каждого релиза.

Запуск из другого каталога:
```bash
cd "$LAB"
"$LAB/executables/delivery-quote-dir/delivery-quote-dir" 3 1250
```

Фактический результат:
```json
{"qty": 3, "unit_price": 1250, "total": 3750, "unit": "minor-units"}
```

Проверка наличия data:
```bash
find "$LAB/executables/delivery-quote-dir" -name metadata.json
```

Важно: пользователю отправляем **весь каталог**, а не только launcher внутри него.

## 33. onefile: теперь один самораспаковывающийся файл

```bash
cd "$LAB/project"

uv run --locked --no-sync pyinstaller \
    --noconfirm \
    --clean \
    --onefile \
    --name delivery-quote-one \
    --collect-data delivery_demo \
    --distpath "$LAB/executables" \
    --workpath "$LAB/pyi-work" \
    --specpath "$LAB" \
    freeze.py
```

Запуск:
```bash
cd "$LAB"
"$LAB/executables/delivery-quote-one" 3 1250
```

Получили тот же JSON.

### 33.1. Что происходит внутри при запуске onefile

```mermaid
flowchart TD
    O["OS запускает executable bootloader"]
    O --> A["Bootloader читает встроенный архив"]
    A --> T["Временный каталог _MEI..."]
    T --> L["Загрузка Python runtime и библиотек"]
    L --> R["Запуск Python entry script"]
    R --> C["Вывод / exit"]
    C --> E["Очистка временных компонентов при штатном завершении"]
```

Onefile — не монолитная статическая компиляция без внешних файлов. При выполнении bootloader подготавливает временную среду, поэтому:
- первый запуск включает распаковку необходимых компонентов;
- временный каталог должен быть доступен и подходить для исполнения;
- аварийное завершение может оставить временные файлы;
- постоянные пользовательские данные нельзя сохранять внутрь временного bundle.

В onedir компоненты уже находятся в отдельном каталоге; диагностировать отсутствующий ресурс или библиотеку проще.

### 33.2. Инспекция физического файла

```bash
file "$LAB/executables/delivery-quote-one"
du -sh "$LAB/executables/"*
ldd "$LAB/executables/delivery-quote-one"
```

Используй ldd только для собственного/доверенного бинарника. Для первичного анализа неизвестных файлов лучше использовать неисполняемую инспекцию формата (file, readelf).

В проверке Linux x86_64:
```text
ELF 64-bit LSB executable, x86-64, dynamically linked,
interpreter /lib64/ld-linux-x86-64.so.2
28M  delivery-quote-dir
9.5M delivery-quote-one
```

ldd показывал libdl, libz, libpthread, libc и динамический загрузчик. То есть bundle не независим от ОС. 28M и 9.5M — округлённый вывод du именно этой сборки, не фиксированный размер PyInstaller-программ.

Проверь также:
```bash
readelf -h "$LAB/executables/delivery-quote-one"
readelf -d "$LAB/executables/delivery-quote-one"
```

### 33.3. Почему executable крупнее wheel

Wheel нашего проекта занимал 2 875 байт. Onefile — 9.5M по du. Потому что wheel хранит наш пакет и метаданные зависимостей, а onefile доставляет часть runtime и собранных библиотек.

## 34. Hooks, hidden imports и data files

Статический анализ не всегда видит динамические импорты:
```python
import importlib

module = importlib.import_module("some_package.plugin")
```

Если имя становится известно только во время исполнения, PyInstaller может не собрать зависимость автоматически.

Варианты настройки:
- --hidden-import MODULE.
- Hooks.
- --collect-data PACKAGE.
- --collect-submodules PACKAGE, если действительно нужны все подпакеты.
- .spec для сложной сборки.

Не используем --collect-all для каждой библиотеки без причины: это увеличивает артефакт и может включить ненужные бинарные компоненты. Сначала воспроизводим проблему onedir и смотрим build warnings.

Нашему пакету принадлежит JSON-ресурс metadata.json, поэтому добавлен --collect-data delivery_demo. Проверенный файл находился в:
```text
delivery-quote-dir/_internal/delivery_demo/data/metadata.json
```

Собранный CLI из этого ресурса читал unit=minor-units. Это доказывает, что ресурс действительно был доступен при исполнении.

### 34.1. Что такое spec

PyInstaller создаёт .spec — исполняемое описание процесса сборки для PyInstaller. В нём представлены Analysis, PYZ, EXE и для onedir дополнительные сборочные компоненты, такие как COLLECT.

После генерации:
```bash
ls "$LAB/"*.spec
sed -n '1,150p' "$LAB/delivery-quote-dir.spec"
```

Пример повторного запуска через собственный spec (он уже содержит параметры состава bundle):
```bash
cd "$LAB/project"
uv run --locked --no-sync pyinstaller \
    --noconfirm \
    --distpath "$LAB/executables" \
    --workpath "$LAB/pyi-work" \
    "$LAB/delivery-quote-dir.spec"
```

Многие параметры уже кодируются в spec, поэтому сборка из spec отличается от повторного запуска всех опций исходной командной строки.

## 35. Кросс-платформенность: почему нельзя собрать один exe для всех

| Target | Где готовить bundle |
|---|---|
| Linux x86_64 | Подходящая Linux x86_64 среда |
| Linux ARM64 | Linux ARM64 (с подтверждённой совместимостью сборки) |
| Windows | Windows соответствующей архитектуры |
| macOS | macOS с подходящим target и архитектурой |

PyInstaller сам по себе не является cross-compiler.

На GNU/Linux нужно учитывать минимальную версию glibc и библиотек target. Сборка в более новом окружении способна не запуститься на старом Linux. PyInstaller не упаковывает все системные библиотеки. Для широкой совместимости выбирают подходящий наиболее старый поддерживаемый target среды сборки, затем проверяют реальную матрицу систем.

На Windows и macOS кроме исполнения учитывают требования к подписи, распространению и системной безопасности. Не советуем отключать антивирус или проверки подписи для установки.

### 35.1. Что отправить получателю

onedir:
```bash
tar -czf "$LAB/delivery-quote-linux-x86_64-0.1.0.tar.gz" \
    -C "$LAB/executables" delivery-quote-dir
```

onefile:
```bash
sha256sum "$LAB/executables/delivery-quote-one"
```

Передавай также инструкцию, поддерживаемую ОС/архитектуру, версию и checksum. Проверяй на чистой целевой системе без установленного Python.

В нашей проверке запуск был из другой директории, без явного вызова Python, на машине сборки. Это подтверждает работу bundle, а не тест на полностью чистой ОС без Python. Совместимость с иными системами не проверялась.

# Часть VIII. Сравнение и выпуск

## 36. Один код — несколько результатов одной проверки

| Поставка | Проверяемый результат | Статус |
|---|---|---|
| Рабочий проект | uv run delivery-quote 3 1250 | Выполнено |
| Source archive + lock | Воссоздан venv в recipient-src | Выполнено |
| Wheel + wheelhouse | pip --no-index, checksum, pip check | Выполнено |
| sdist | Build и установка | Выполнено |
| Wheel + server deps | HTTP 200, HTTP 422, graceful stop | Выполнено локально |
| systemd | Синтаксис service unit | Проверен, служба не запущена |
| PyInstaller onedir | CLI + data resource | Собран и запущен |
| PyInstaller onefile | ELF CLI bundle | Собран и запущен |
| Docker | Dockerfile, Compose, команды передачи | Не запущено: Docker отсутствует |
| Package index | twine check | Выполнено с warnings; без upload |

Все успешные CLI-run вернули qty=3, unit_price=1250, total=3750 и unit=minor-units. У HTTP-варианта проверены тот же результат и отказ при неверном вводе.

## 37. Как выбрать способ доставки

```mermaid
flowchart TD
    A["Кто будет пользоваться?"]
    A --> B["Python-разработчики"]
    A --> C["Конечные пользователи"]
    A --> D["Клиенты через сеть"]
    B --> E{"Нужны исходники?"}
    E -->|Да| F["Source + lock / Git"]
    E -->|Нет| G["Wheel / private index / PyPI"]
    C --> H{"Есть нужный Python?"}
    H -->|Да| I["Wheel + pipx / uv tool"]
    H -->|Нет| J["PyInstaller по target"]
    D --> K{"Есть контейнерная инфраструктура?"}
    K -->|Да| L["Docker image + supervisor"]
    K -->|Нет| M["Wheel / Source + venv + systemd"]
```

| Требование | Выбор |
|---|---|
| Библиотека для import | Wheel + index |
| Обучающий проект с кодом | Source + uv.lock |
| Внутренняя утилита среди Python-разработчиков | Wheel + внутренний индекс / pipx |
| Сервер без доступа к PyPI | Wheelhouse или сохранённый image |
| API в инфраструктуре компании | Image + выбранный оркестратор либо venv + supervisor |
| Desktop / CLI для пользователей без Python | Platform-specific bundle |
| Нужен доступ к логике только по сети | Разворачиваем сервер, отдаём API/интерфейс |

Docker и PyInstaller не универсальная замена wheel. Wheel — стандарт Python distribution. Docker — артефакт пользовательской среды для контейнерного исполнения. PyInstaller — bundle для запуска приложения.

## 38. Чек-лист релиза

### Перед сборкой

- [ ] Выбран commit и версия проекта.
- [ ] Есть точный список поддерживаемых Python и платформ.
- [ ] Lock актуален.
- [ ] Приложение проходит проверки на исходниках.
- [ ] README, лицензия и metadata подготовлены для выбранной поставки.
- [ ] Секреты не входят в build context.

### Сборка и проверка

- [ ] Артефакты созданы в чистом каталоге.
- [ ] Package resources присутствуют.
- [ ] Выполнена установка в новое окружение.
- [ ] smoke test проведён вне исходной директории.
- [ ] Зафиксированы checksum, target platform, версии build tools.
- [ ] Для Docker проверены порт, user, health и shutdown.
- [ ] Для PyInstaller проверены onedir и нужный финальный режим на target.

### Развёртывание

- [ ] Артефакт доставлен по аутентифицированному каналу.
- [ ] Runtime-конфигурация и секреты переданы отдельно.
- [ ] Сервис работает от необходимых, а не избыточных прав.
- [ ] Логи и health доступны.
- [ ] Предусмотрен откат.
- [ ] Состояние и данные имеют собственную стратегию хранения и backup.

### После выпуска

- [ ] Версия релиза однозначно идентифицируема.
- [ ] Удалены только ненужные временные файлы.
- [ ] Старые релизы и данные сохранены по политике хранения.
- [ ] Операторы знают, как запустить, остановить и диагностировать приложение.

## 39. Типовые неисправности

| Симптом | Проверяем | Действие |
|---|---|---|
| ModuleNotFoundError после установки wheel | sys.executable, site-packages, содержимое wheel, зависимости | Исправить сборку/установить в правильный venv |
| FileNotFoundError для package data | ZIP wheel и bundle | Описать package-data, collect-data |
| Requires-Python mismatch | python --version, metadata | Выбрать совместимый Python |
| No matching distribution | Platform tags, Python ABI, index | Подготовить подходящий wheel или runtime |
| Ошибка uv sync --locked | pyproject и lock | Обновить lock и релиз на стороне автора |
| API недоступен | Логи, ss, curl, bind address, port | Устранить проблему запуска или сети |
| Контейнер exited | docker logs, inspect State | Проверить CMD и ошибку процесса |
| Port already allocated | docker ps, ss | Использовать свободный порт или убрать свой старый контейнер |
| Permission denied при записи | UID/GID и mount | Настроить необходимые права без избыточных привилегий |
| PyInstaller missing module | Analysis warnings, onedir | Уточнить hidden import или hook |
| Linux binary не запускается | Архитектура, ELF loader, glibc | Сборка и тест на совместимом target |
| После обновления сломались данные | Версии схем и миграции | Выполнить согласованный план восстановления |

## 40. Контрольные задания

### 1. Source vs wheel

В новом Bash повтори передачу исходников и установку wheel. В обоих случаях выведи:
```python
import sys
import delivery_demo

print(sys.executable)
print(delivery_demo.__file__)
```

Объясни, что меняется между исходной структурой src, editable-установкой и обычным wheel.

### 2. Установка в закрытом контуре

1. Экспортируй CLI-зависимости в requirements-cli.txt.
2. Скачай wheels в wheelhouse.
3. Создай checksum manifest.
4. Установи зависимости с --no-index.
5. Установи проект.
6. Запусти CLI в новой папке.
7. Объясни, какие компоненты остаются внешними (Python, pip, libc в Linux).

### 3. API

1. Запусти uvicorn по инструкции.
2. Получи /health.
3. Получи /quote с правильными параметрами.
4. Передай qty=0.
5. Сравни коды HTTP и объясни, на каком уровне проверяются аргументы.
6. Останови процесс, проверь, что порт больше не слушается.

### 4. Docker (на своей машине с Docker)

1. Создай Dockerfile и .dockerignore.
2. Собери image.
3. Проверь metadata image.
4. Запусти CLI как override CMD.
5. Запусти API с port mapping на localhost.
6. Проверь пользователя контейнера.
7. Удали контейнер, но не image.
8. Повтори с Compose.
9. Сохрани image в tar и проверь checksum.

### 5. PyInstaller

1. Собери onedir.
2. Найди JSON-ресурс.
3. Запусти onedir из другого cwd.
4. Собери onefile.
5. Изучи file / readelf.
6. Сравни размер.
7. Упакуй готовый артефакт для target и протестируй на чистой целевой машине.

### 6. Выбор стратегии

Для каждого случая выбери формат и обоснуй:
- Внутренняя библиотека анализа.
- Скрипт для коллег, у которых уже есть Python.
- API для обработки заявок.
- CLI для пользователя, у которого нет Python.
- Сервер предприятия без доступа к публичному PyPI.

Не выбирай автоматически Docker для всех пяти случаев.

## 41. Проверенная среда и ограничения

Лаборатория выполнена 27.12.2026:
- Debian GNU/Linux 13, x86_64.
- CPython 3.12.16.
- uv 0.13.15.
- Click 8.5.1, FastAPI 0.169.0, Uvicorn 0.58.0.
- PyInstaller 6.22.3.
- pip 26.3.1 в wheelhouse recipient venv.
- systemd-analyze из systemd 257.

Проверены в реальной среде:
- uv lock и sync.
- Source archive и отдельная non-editable установка.
- uv build: sdist, затем wheel.
- Установка sdist в новое окружение.
- Экспорт hashed requirements.
- Скачивание wheelhouse, sha256sum -c, pip установка с --no-index и --require-hashes, pip check.
- Установка серверного extra через отдельный экспорт.
- HTTP 200 и 422, завершение Uvicorn.
- Проверка unit-файла через systemd-analyze verify.
- PyInstaller onedir и onefile, resource и ELF.
- twine check для обоих дистрибутивов: passed with warnings из-за отсутствия long_description metadata.

Ограничения:
- Docker/Podman отсутствовали; Docker-часть не исполнялась.
- Реальный удалённый сервер не подключён; deployment через SSH, Nginx/TLS и запуск systemd service не проводились.
- Публикация в TestPyPI/PyPI и registry не выполнялась.
- Офлайн-установка wheel проверена через отсутствие обращения к package index, а не отключение аппаратной сети.
- Отдельные venv имитируют чистого получателя на той же ОС, не вторую физическую машину.
- Целевые Windows/macOS/другие Linux и запуск PyInstaller на машине без Python не тестировались.

## 42. Главная шпаргалка

```bash
# Разработка
uv lock
uv sync --locked
uv run --locked delivery-quote 3 1250

# Source distribution / wheel
uv build
uvx twine check dist/*

# Экспорт зафиксированных runtime-зависимостей
uv export --locked --no-default-groups --no-emit-project \
    --format requirements-txt --output-file requirements-cli.txt

# Wheel recipient
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python ./delivery_demo-0.1.0-py3-none-any.whl

# Server
.venv/bin/python -m uvicorn delivery_demo.api:app \
    --host 127.0.0.1 --port 18765

# Docker
docker build -t delivery-api:0.1.0 .
docker run --rm -p 127.0.0.1:18766:8000 delivery-api:0.1.0

# PyInstaller
uv sync --locked --no-default-groups --group build-exe
uv run --locked --no-sync pyinstaller --onedir \
    --collect-data delivery_demo freeze.py
```

Каждая группа команд относится к своему рабочему каталогу и подготовленной среде из предыдущих разделов. Не выполняй механически всю шпаргалку как один скрипт: например, API требует extra server, wheel recipient — наличия файла wheel в используемой директории, а Docker — работающего Engine.

> [!success] Итог
> Wheel переносит пакет, но не Python.
> Source + lock позволяет восстановить проектную среду.
> Wheelhouse делает установку пакетов независимой от доступа к package index.
> Docker image доставляет пользовательскую среду и конфигурацию запуска.
> PyInstaller собирает приложение с Python-runtime для конкретной платформы.
> Серверный deployment добавляет жизненный цикл процесса, доступ, наблюдаемость и обновления.
>
> Сначала выбираем, **что должен сделать получатель**, затем выбираем формат поставки.

## 43. Официальные источники

- [Python Packaging User Guide: Packaging Python projects](https://packaging.python.org/en/latest/tutorials/packaging-projects/)
- [PyPA: Using TestPyPI](https://packaging.python.org/en/latest/guides/using-testpypi/)
- [pip: Secure installs](https://pip.pypa.io/en/stable/topics/secure-installs/)
- [pip: download](https://pip.pypa.io/en/stable/cli/pip_download/)
- [uv: Locking and syncing](https://docs.astral.sh/uv/concepts/projects/sync/)
- [uv: Docker integration](https://docs.astral.sh/uv/guides/integration/docker/)
- [uv: CLI reference](https://docs.astral.sh/uv/reference/cli/)
- [FastAPI: Deployment concepts](https://fastapi.tiangolo.com/deployment/concepts/)
- [Uvicorn: Settings](https://www.uvicorn.org/settings/)
- [systemd.service](https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html)
- [systemd.exec](https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html)
- [Docker: Dockerfile reference](https://docs.docker.com/reference/dockerfile/)
- [Docker: Multi-stage builds](https://docs.docker.com/build/building/multi-stage/)
- [Docker: Publishing ports](https://docs.docker.com/engine/network/port-publishing/)
- [Docker: Storage](https://docs.docker.com/engine/storage/)
- [Docker: Compose](https://docs.docker.com/compose/)
- [PyInstaller: Manual](https://pyinstaller.org/en/stable/)
- [PyInstaller: Operating mode](https://pyinstaller.org/en/stable/operating-mode.html)
- [PyInstaller: Usage](https://pyinstaller.org/en/stable/usage.html)

## 44. Следующий этап

[[10_Capstone_Project|10. Итоговый проект]]

На следующем этапе объединяем весь пройденный материал в один полный инженерный цикл:
1. Создать проект с нуля.
2. Спроектировать package layout.
3. Добавить зависимости и lock.
4. Создать CLI.
5. Настроить pyproject.toml, build backend и entry point.
6. Собрать distribution.
7. Установить в чистое окружение.
8. Проверить способ доставки на целевой машине.
9. Подготовить общую шпаргалку по ответственности всех инструментов.

Вернуться: [[00_Python_Engineering_Roadmap|Карта курса]].
