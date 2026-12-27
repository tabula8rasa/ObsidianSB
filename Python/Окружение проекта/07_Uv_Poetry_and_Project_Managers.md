---
title: "07 — uv, Poetry, PDM, Hatch и conda"
tags:
  - python
  - python-engineering
  - uv
  - poetry
  - dependency-management
  - project-management
aliases:
  - uv and Poetry
  - Python project managers
---

# 07 — uv, Poetry и другие менеджеры Python-проектов

[[00_Python_Engineering_Roadmap|Карта курса]] · [[06_Build_and_Publish|Предыдущая глава: сборка и публикация]] · [[08_Python_Versions_and_Tools|Следующая глава: версии Python и CLI-инструменты]]

> [!abstract] Главный вопрос
> Какие уже знакомые нам механизмы автоматизируют uv, Poetry, PDM, Hatch и conda? Что происходит с pyproject.toml, lock-файлом, venv, установленными метаданными и дистрибутивами при вызове каждой команды?

Главные лабораторные работы проверены на Linux, CPython 3.12.16, **uv 0.13.15** и **Poetry 2.2.1**. Обзоры PDM, Hatch и conda основаны на официальной документации; эти три инструмента в данном эксперименте не запускались.

Версии закреплены для воспроизведения проверок, не как утверждение о том, что это последние доступные релизы.

---

## 1. Почему появились менеджеры проектов

До этого мы умели выполнить весь workflow самостоятельно.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install ...
pip-compile requirements.in
pip-sync requirements.txt
python -m build
python -m twine check dist/*
```

Каждый компонент решает отдельную задачу.

```mermaid
flowchart TD
    A["Python и import"] --> B["venv: отдельное окружение"]
    B --> C["pip: поиск и установка"]
    D["requirements / pyproject"] --> E["Resolver"]
    C --> E
    E --> F["Зафиксированное решение"]
    F --> G["Синхронизация venv"]
    D --> H["Build backend"]
    H --> I["wheel / sdist"]
    I --> J["Публикация"]
```

Проблема ручного workflow:

- Нужно постоянно помнить, какой интерпретатор выбран.
- Нужно согласовывать набор прямых требований и результат разрешения.
- Нужно следить за тем, чтобы установленное окружение соответствовало lock-файлу.
- Нужно отдельно выбирать dev-зависимости, extras и источники пакетов.
- Нужно не забывать выполнять подготовку окружения перед командой.

Менеджер проектов объединяет эти операции в последовательный workflow.

Это не новый способ исполнения Python-кода. После установки модуль по-прежнему импортируется CPython через знакомую систему импорта.

---

## 2. Разделяем уровни инструментов

| Уровень | Изученные сущности | Что делает менеджер проекта |
|---|---|---|
| Версия интерпретатора | CPython | Выбирает доступный Python; некоторые менеджеры умеют отдельно получать версии Python |
| Окружение | venv | Создаёт или выбирает окружение проекта |
| Декларация | pyproject.toml | Читает и редактирует требования |
| Разрешение | resolver | Определяет совместимые версии |
| Lock | uv.lock, poetry.lock, pdm.lock, pylock.toml | Записывает выбранные зависимости и артефакты |
| Установка | wheel, site-packages | Скачивает и устанавливает нужные проекты |
| Запуск | Python, CLI | Запускает команды выбранным окружением |
| Сборка | PEP 517 frontend/backend | Вызывает сборку или предоставляет собственный workflow сборки |

Главный принцип:

> Менеджер проектов — координатор. Метаданные, форматы дистрибутивов, механизмы Python и итоговые импортируемые файлы остаются различимыми.

Не каждый менеджер реализует все уровни одинаковым способом.

---

## 3. Карта инструментов

| Инструмент | Главная область |
|---|---|
| uv | Управление Python-проектом, окружением, зависимостями, lock и запуском; дополнительные интерфейсы для pip-style команд и Python-версий |
| Poetry | Управление зависимостями и проектным окружением, собственный lock и упаковка проекта |
| PDM | Менеджер проектов Python с декларациями pyproject.toml и собственным workflow разрешения/lock |
| Hatch | Управление окружениями, командами разработки, тестами и сборкой; интеграция с Hatchling |
| conda | Менеджер окружений и пакетов с поддержкой Python и непитоновских компонентов |

Важно отличать:

- Hatch — менеджер инструментов и окружений.
- Hatchling — build backend.
- Poetry — менеджер проекта и CLI.
- poetry-core — backend.
- uv — отдельный инструмент; при сборке он способен работать с настроенным backend.
- setuptools — backend, а не полноценный менеджер проектного lock-файла.

Мы детально изучаем uv и Poetry, а затем коротко сравниваем остальные варианты.

---

# Часть I. uv

## 4. Как устроен uv

Проверь:

```bash
command -v uv
uv --version
uv cache dir
```

В нашей проверке:

```text
uv 0.13.15 (x86_64-unknown-linux-gnu)
/home/.../.cache/uv
```

uv реализован как самостоятельный инструмент, написанный на Rust. Его CLI не требует, чтобы пакет pip был установлен в каждом целевом venv.

Это не означает, что uv заменяет CPython. Когда запускается Python-приложение, всё равно работает выбранный Python-интерпретатор.

Установка uv зависит от системы. Начни с проверки доступной команды и официальной инструкции:

- [Installing uv](https://docs.astral.sh/uv/getting-started/installation/)

Если uv уже установлен пакетным менеджером ОС, используй его или осознанно выбери другую установку. Не смешивай несколько одноимённых CLI без проверки PATH.

Для воспроизведения лаборатории можно установить соответствующую версию uv в отдельное инструментальное окружение, если версия доступна для твоей платформы. Возможности pipx и управления самостоятельными инструментами подробнее разберём в главе 08.

### Два режима интерфейса

```mermaid
flowchart TD
    U["uv"] --> P["Project interface"]
    U --> M["pip-compatible interface"]
    P --> A["uv add / remove"]
    P --> B["uv lock / sync / run"]
    P --> C["pyproject.toml + uv.lock"]
    M --> D["uv pip install"]
    M --> E["uv pip compile / sync"]
    M --> F["requirements / целевое окружение"]
```

Это очень важное разграничение. Команда `uv pip install` не равна `uv add`.

---

## 5. Создаём две независимые копии проекта

Используем domain_tool из [[06_Build_and_Publish|главы 06]].

Исходный проект содержит:

- Пакет src/domain_tool.
- Систему сборки setuptools.
- Runtime dependency idna.
- Extra pretty с colorama.
- Dependency groups test, lint, dev.
- CLI entry point domain-encode.
- JSON-ресурс и тест.

Структура лаборатории:

```text
07-managers/
├── uv-project/
├── poetry-project/
└── .venv-poetry-tools/
```

```bash
mkdir -p ~/python-engineering/07-managers
cd ~/python-engineering/07-managers

PREV="$HOME/python-engineering/06-build/project"

for p in uv-project poetry-project; do
    mkdir -p "$p/src"
    cp "$PREV/pyproject.toml" "$PREV/README.md" "$PREV/MANIFEST.in" "$p/"
    cp -r "$PREV/src/domain_tool" "$p/src/"
    cp -r "$PREV/tests" "$PREV/docs" "$p/"
done
```

Не копируем:

- Старые venv.
- Dist.
- Чужие lock-файлы.
- Папку egg-info за пределами src/domain_tool.

В обеих копиях установи:

```toml
[project]
version = "0.3.0"
```

Это изменение версии для данного учебного этапа.

В uv-project пока сохраняем backend setuptools и остальные поля главы 06.

В poetry-project поменяем backend позднее.

Ни один из этих учебных проектов не публикуем.

---

## 6. uv project: создание lock-файла

Перейди в первый проект:

```bash
cd ~/python-engineering/07-managers/uv-project
```

Выберем установленный базовый Python:

```bash
BASE_PYTHON="$(command -v python3)"
"$BASE_PYTHON" --version
```

В новой лабораторной оболочке без другого активированного venv:

```bash
uv lock --python "$BASE_PYTHON" --no-python-downloads
```

- `--python` — явно выбирает подходящий интерпретатор для операции.
- `--no-python-downloads` — в данном эксперименте запрещает автоматическое получение новых версий Python.

Проверенный результат:

```text
Using CPython 3.12.16 interpreter at: /.../bin/python3
Resolved 9 packages ...
```

После команды появится uv.lock.

```bash
ls -la
head -n 35 uv.lock
```

### Что внутри uv.lock

Фрагмент:

```toml
version = 1
revision = 5
requires-python = ">=3.11"

[[package]]
name = "course-domain-tool"
version = "0.3.0"
source = { editable = "." }
dependencies = [
    { name = "idna" },
]

[package.optional-dependencies]
pretty = [
    { name = "colorama" },
]
```

Это фрагмент фактического lock-файла проверенного uv. Формат и номера revision являются деталями конкретной поддерживаемой версии формата.

Запись другого пакета содержит:

- Имя и выбранную версию.
- Источник registry или иной источник.
- Связи с зависимостями.
- URL артефактов, хеши и другие сведения.
- Условия применимости, если они необходимы.

uv.lock — собственный формат uv.

Он описывает универсальное разрешение в контексте заявленного диапазона Python и применимых маркеров, а не только список объектов одного текущего процесса.

Возможность универсального lock не отменяет необходимости тестировать установку для целевых платформ и версий интерпретатора.

### Читаем lock как TOML

```bash
"$BASE_PYTHON" - <<'PY'
import tomllib

with open("uv.lock", "rb") as f:
    lock = tomllib.load(f)

print("keys:", list(lock))
print("requires-python:", lock.get("requires-python"))

for item in lock["package"]:
    print(item["name"], item.get("version"), item.get("source"))
PY
```

В нашем эксперименте lock содержит:

```text
colorama
course-domain-tool
idna
iniconfig
packaging
pluggy
pygments
pytest
ruff
```

Заметь: lock включает optional extra и зависимости разработки, даже если мы позднее установим только runtime-набор.

Это ещё раз показывает отличие между полным разрешением и выбором поднабора для конкретной среды.

---

## 7. uv sync: из lock-файла в установленное окружение

Предыдущая команда создала решение. Теперь реализуем его:

```bash
uv sync --locked --python "$BASE_PYTHON" --no-python-downloads
```

Проверенный сокращённый вывод:

```text
Creating virtual environment at: .venv
Resolved 9 packages
Building course-domain-tool @ file:///.../uv-project
Installed 8 packages
```

Почему установлено восемь, а lock содержал девять?

- Основной проект и его обычные зависимости установлены.
- Группа dev включает test и lint.
- Extra pretty с colorama по умолчанию не выбран.

Проверим:

```bash
uv pip list --python .venv/bin/python
```

И физическое устройство:

```bash
cat .venv/pyvenv.cfg
ls -l .venv/bin
```

Это обычное виртуальное окружение Python с собственной конфигурацией и установленными проектами.

### Как установлен собственный проект

```bash
.venv/bin/python - <<'PY'
import sys
import domain_tool
import importlib.metadata as m

print("executable:", sys.executable)
print("prefix:", sys.prefix)
print("module:", domain_tool.__file__)
print("version:", m.version("course-domain-tool"))
print("idna:", m.version("idna"))
PY
```

Проверенные ключевые результаты:

```text
executable: /.../uv-project/.venv/bin/python
prefix: /.../uv-project/.venv
module: /.../uv-project/src/domain_tool/__init__.py
version: 0.3.0
idna: 3.22
```

В нашем проекте uv выполнил editable installation собственного проекта. Это связано с тем, что проект пакуется и имеет систему сборки.

При необходимости для deployment используется другой режим установки, например `--no-editable`.

### А где pip?

```bash
.venv/bin/python -c 'import importlib.util; print(importlib.util.find_spec("pip"))'
```

В проверенном новом uv-окружении:

```text
None
```

Проект установлен и работает без установленного pip в целевой среде.

uv умеет осуществлять установку самостоятельно. Отсутствие Python-модуля pip не означает отсутствие механизма импорта или установленных wheel.

---

## 8. uv run: какую команду запускает менеджер

```bash
uv run --locked domain-encode пример.рф
```

Проверенный вывод:

```text
xn--e1afmkfd.xn--p1ai
```

```bash
uv run --locked python -c 'import sys; print(sys.executable)'
```

```text
/.../uv-project/.venv/bin/python
```

Схема:

```mermaid
flowchart TD
    A["uv run --locked ..."] --> B["Найти проект"]
    B --> C["Проверить lock"]
    C --> D["Подготовить выбранное окружение"]
    D --> E["Запустить команду с его PATH / Python"]
    E --> F["CPython или CLI"]
```

В отличие от простого вызова .venv/bin/python, uv run в проектном режиме по умолчанию обеспечивает актуальность окружения и lock-файла в рамках своих параметров.

Используй явные флаги, если требуется определённая политика.

### Lock policy

| Опция | Назначение |
|---|---|
| `uv lock --check` | Проверить актуальность существующего uv.lock |
| `uv sync --locked` | Разрешить синхронизацию только при актуальном lock, без его обновления |
| `uv run --locked ...` | Не разрешать менеджеру менять lock-файл при запуске |
| `--frozen` | Использовать существующий lock без проверки его соответствия изменённым декларациям |
| `--no-sync` для run | Пропустить синхронизацию окружения |

`--locked` и `--frozen` — не синонимы. Первый режим требует актуальности lock, второй использует зафиксированное решение без этой проверки.

`uv sync` по умолчанию выполняет exact sync: убирает ненужные проекты из управляемого окружения. `uv run` по умолчанию использует менее строгую политику синхронизации и не обязан удалять лишние проекты; для строгой очистки у run предусмотрен `--exact`.

---

## 9. Группы и extras: uv меняет установленный поднабор

Наш pyproject.toml:

```toml
[project]
dependencies = ["idna>=3.10,<4"]

[project.optional-dependencies]
pretty = ["colorama>=0.4.6,<1"]

[dependency-groups]
test = ["pytest>=8,<9"]
lint = ["ruff>=0.8,<1"]
dev = [{ include-group = "test" }, { include-group = "lint" }]
```

В стандартной конфигурации uv группа dev выбирается по умолчанию.

Значит:

```bash
uv sync --locked
```

устанавливает проект, runtime dependencies и выбранную dev-группу.

### Runtime + extra без группы dev

```bash
uv sync --locked --no-dev --extra pretty

uv run --locked --no-dev --extra pretty \
  domain-encode --color пример.рф
```

Проверено:

- colorama установлен.
- pytest, Ruff и их ненужные на данном этапе транзитивные зависимости удалены.
- CLI с extra pretty работает.

### Только основной набор

```bash
uv sync --locked --no-dev
```

В нашей конфигурации без дополнительных default groups удаляется colorama, поскольку extra больше не выбран.

Если проект настроил иные группы по умолчанию, для строгого исключения этих групп существует `--no-default-groups`. Выбор точных параметров зависит от декларации конкретного проекта.

### Lock и installed state

```mermaid
flowchart TD
    L["uv.lock: полное решение"] --> A["dev"]
    L --> B["main"]
    L --> C["pretty extra"]
    A --> X["Выбранное множество пакетов"]
    B --> X
    C --> X
    X --> V["Фактический site-packages"]
```

Группы могут быть описаны в lock, но не установлены в текущем окружении.

Вывод `uv tree` также исследует разрешённый граф проекта и способен показывать ветви extras и групп. Поэтому он не всегда совпадает со списком фактически установленных дистрибутивов.

Проверяй отдельно:

```bash
uv tree --locked
uv pip list --python .venv/bin/python
```

---

## 10. uv add и uv remove: изменения проектной декларации

Добавим временную учебную зависимость:

```bash
uv add --dev "typing-extensions>=4.12,<5"
```

В нашей лаборатории произошло три действия:

1. Изменился pyproject.toml — в существующую dev-группу добавлена строка.
2. Resolver обновил uv.lock.
3. uv выполнил необходимую синхронизацию окружения.

Проверяем:

```bash
grep -A8 '^dev =' pyproject.toml
uv lock --check
```

Результат:

```toml
dev = [
    { include-group = "test" },
    { include-group = "lint" },
    "typing-extensions>=4.12,<5",
]
```

Версия кандидата выбрана resolver. Содержимое lock фиксирует точную версию.

Теперь удаляем временную зависимость:

```bash
uv remove --dev typing-extensions
uv lock --check
```

```bash
uv run --locked pytest
uv run --locked ruff check src tests
```

Проверено:

```text
1 passed
All checks passed!
```

Ключевое отличие от pip install:

```mermaid
flowchart TD
    A["uv add"] --> B["pyproject.toml"]
    B --> C["Resolver"]
    C --> D["uv.lock"]
    D --> E["Синхронизация .venv"]
```

Пользователь задаёт новое намерение проекта, а не просто добавляет файлы в текущую среду.

---

## 11. uv pip install не равен uv add

### Контрольный эксперимент

Сначала оставим только runtime-набор:

```bash
uv sync --locked --no-dev
```

Сохраним хеши декларации и lock:

```bash
sha256sum pyproject.toml uv.lock > manifest-before.sha256
```

Теперь установим colorama непосредственно в окружение через pip-compatible интерфейс:

```bash
uv pip install --python .venv/bin/python colorama==0.4.6
uv pip list --python .venv/bin/python
```

Теперь colorama установлен, хотя extra мы не выбирали.

Проверяем:

```bash
sha256sum -c manifest-before.sha256
```

Фактический результат:

```text
pyproject.toml: OK
uv.lock: OK
```

Значит, ни декларация проекта, ни lock не изменились.

```mermaid
flowchart TD
    A["uv pip install"] --> B["Разрешение указанного требования"]
    B --> C["Изменение целевого site-packages"]
    D["pyproject.toml"] --> E["Без изменения"]
    F["uv.lock"] --> G["Без изменения"]
```

Теперь снова:

```bash
uv sync --locked --no-dev
uv pip list --python .venv/bin/python
```

В проверенном окружении:

```text
Uninstalled ...
 - colorama==0.4.6
```

Exact sync вернул окружение к выбранному поднабору lock.

### Вывод

Для проектных зависимостей используем project interface:

```bash
uv add ...
uv remove ...
uv lock ...
uv sync ...
```

Для самостоятельного управления существующей средой или requirements-workflow используем pip-compatible интерфейс:

```bash
uv pip install ...
uv pip compile ...
uv pip sync ...
```

Не смешивай оба способа без понимания того, какой файл считается источником истины.

---

## 12. uv pip compile и uv pip sync без uv-проекта

uv может использоваться даже без проектного uv.lock.

В отдельной папке создадим простой requirements-workflow:

```bash
cd ~/python-engineering/07-managers
mkdir -p pip-mode
cd pip-mode

printf 'idna==3.10\n' > requirements.in

uv venv --python "$(command -v python3)" --no-python-downloads .venv
```

Создаём локальный источник из главы 06:

```bash
WHEELHOUSE="$HOME/python-engineering/06-build/wheelhouse"
```

Если wheelhouse ещё не создан, повтори подготовку локальных wheel из предыдущей главы.

Компилируем:

```bash
uv pip compile \
  --no-index \
  --find-links="$WHEELHOUSE" \
  --generate-hashes \
  requirements.in \
  -o requirements.txt
```

Синхронизируем:

```bash
uv pip sync \
  --python .venv/bin/python \
  --no-index \
  --find-links="$WHEELHOUSE" \
  --strict \
  requirements.txt
```

Проверенный вывод импорта:

```bash
.venv/bin/python -c 'import idna; print(idna.__version__)'
```

```text
3.10
```

`uv pip sync` ожидает зафиксированный полный набор требований. Если транзитивные зависимости отсутствуют в переданных данных, он не должен рассматриваться как автоматическая замена стадии компиляции полного графа. `--strict` включает диагностику недостающих транзитивных требований.

Сравни с главой 04:

| pip-tools | uv pip interface |
|---|---|
| pip-compile | uv pip compile |
| pip-sync | uv pip sync |
| pip install | uv pip install |

Эти команды не абсолютно одинаковы по всем параметрам и частным сценариям, но решают сопоставимые задачи.

Вернись к uv-проекту:

```bash
cd ../uv-project
```

---

## 13. Экспорт uv.lock и понятие universal lock

Другой инструмент не обязан понимать собственный формат uv.lock. Поэтому uv предоставляет export.

### Requirements

```bash
uv export --locked --no-dev \
  --format requirements-txt \
  --output-file requirements-export.txt
```

В проверенном результате присутствовали:

```text
-e .
idna==3.22 \
    --hash=sha256:...
```

Это означает, что экспорт может включать сам локальный проект как editable requirement.

Для отдельного файла только внешних runtime-зависимостей:

```bash
uv export --locked --no-dev --no-emit-project \
  --format requirements-txt \
  --output-file runtime.txt
```

Проверено: секция собственного проекта `-e .` исключена, а idna записан с выбранной версией и допустимыми хешами.

Для production-установки проекта используй wheel собственного приложения или другую осознанную схему доставки; не считай экспорт editable root неизменяемым release artifact.

### pylock.toml

В проверенном uv можно экспортировать стандартный формат PEP 751:

```bash
uv export --locked --no-dev --output-file pylock.toml
```

В результате:

```toml
lock-version = "1.0"
created-by = "uv"
requires-python = ">=3.11"

[[packages]]
name = "course-domain-tool"
directory = { path = ".", editable = true }

[[packages]]
name = "idna"
version = "3.22"
```

Полный результат содержит данные источников и артефактов.

`uv.lock` и `pylock.toml` — разные форматы. Экспорт преобразует решение в другой формат с его выразительными возможностями. Не следует вручную переименовывать uv.lock в pylock.toml.

---

## 14. uv build, кеш и скорость

### Сборка

```bash
uv build
```

Проверено:

```text
Successfully built dist/course_domain_tool-0.3.0.tar.gz
Successfully built dist/course_domain_tool-0.3.0-py3-none-any.whl
```

В сформированном WHEEL:

```text
Generator: setuptools (84.2.1)
```

Почему не uv?

Потому что в нашем pyproject.toml выбран setuptools.build_meta. uv управляет workflow сборки, а конкретный backend создаёт артефакт.

```mermaid
flowchart LR
    A["uv build"] --> B["build-system"]
    B --> C["setuptools backend"]
    C --> D["sdist и wheel"]
```

Публикацию uv поддерживает отдельным workflow; в этой главе его не запускаем.

### Cache

```bash
uv cache dir
du -sh "$(uv cache dir)"
```

uv кеширует данные индекса, артефакты, результаты сборки и подготовленные пакеты в своей cache infrastructure. Конкретная внутренняя layout-схема зависит от версии.

При установке uv способен применять связывание или копирование подготовленных файлов согласно платформе, файловой системе и настройкам link mode.

В нашей проверке uv сообщал:

```text
Failed to hardlink files; falling back to full copy.
```

В проверке hardlink не сработал; uv продолжил установку копированием. Точная причина ошибки не устанавливалась.

Можно явно указать copy mode, когда это соответствует устройству среды:

```bash
uv sync --locked --link-mode=copy
```

Не следует считать, что все uv-окружения автоматически используют один физический файл или одну общую установку пакета. Каждый venv имеет собственные пути установки; оптимизация хранения — отдельный механизм.

Быстродействие зависит от кеша, числа кандидатов, сети, сборки, файловой системы и конкретного workload. Сравнения абсолютной скорости требуют отдельного контролируемого benchmark. В данной главе такой тест не проводился.

---

# Часть II. Poetry

## 15. Как устроен Poetry

Poetry — менеджер проектов, зависимостей и упаковки.

Как и uv, он использует pyproject.toml как проектный вход и создаёт собственный lock.

```mermaid
flowchart TD
    P["Poetry CLI"] --> A["pyproject.toml"]
    P --> B["Resolver"]
    B --> C["poetry.lock"]
    P --> D["Управление окружением"]
    C --> E["Установка / sync"]
    E --> D
    P --> F["Сборка пакета"]
```

Poetry нельзя сводить исключительно к poetry-core.

- Poetry — основной инструмент workflow.
- poetry-core — backend, используемый при сборке соответствующего проекта.
- Python-интерпретатор приложения не является процессом Poetry.

### Tool environment

В нашем тесте Poetry установлен в собственный venv, отдельно от приложения:

```bash
cd ~/python-engineering/07-managers

python3 -m venv .venv-poetry-tools

.venv-poetry-tools/bin/python -m pip install poetry==2.2.1

.venv-poetry-tools/bin/poetry --version
```

Проверено:

```text
Poetry (version 2.2.1)
```

Не устанавливаем Poetry в сам venv приложения, чтобы его собственные зависимости и lock приложения не конфликтовали.

Предложенные команды ориентированы на проверенный релиз. Наличие и синтаксис отдельных команд следует проверять по установленной версии.

---

## 16. Подготовка Poetry-проекта

Перейди:

```bash
cd ~/python-engineering/07-managers/poetry-project
```

Мы уже скопировали исходный проект.

Для этого эксперимента заменим backend:

```toml
[build-system]
requires = ["poetry-core>=2.2,<3"]
build-backend = "poetry.core.masonry.api"
```

Удалим:

```toml
[tool.setuptools.packages.find]
where = ["src"]

[tool.setuptools.package-data]
domain_tool = ["data/*.json"]
```

Добавим:

```toml
[tool.poetry]
packages = [{ include = "domain_tool", from = "src" }]
```

Сохраняем стандартные метаданные:

```toml
[project]
name = "course-domain-tool"
version = "0.3.0"
description = "A small course project for encoding domain names"
readme = "README.md"
requires-python = ">=3.11"
authors = [{ name = "Course example" }]
keywords = ["idna", "domain"]
classifiers = ["Programming Language :: Python :: 3"]
dependencies = ["idna>=3.10,<4"]

[project.optional-dependencies]
pretty = ["colorama>=0.4.6,<1"]

[project.scripts]
domain-encode = "domain_tool.cli:main"

[dependency-groups]
test = ["pytest>=8,<9"]
lint = ["ruff>=0.8,<1"]
dev = [{ include-group = "test" }, { include-group = "lint" }]
```

Остальные поля, включая README, urls и настройки тестов, сохраняются из исходного проекта.

Poetry 2.x поддерживает стандартные PEP 621-метаданные. В старых проектах встретишь:

```toml
[tool.poetry.dependencies]
python = ">=3.11"
idna = "^3.10"
```

Это пример Poetry-specific декларации, применявшейся до распространения PEP 621 и продолжающей использоваться в поддерживаемых сценариях.

Синтаксис `^3.10` относится к Poetry, а не к строке требований PEP 508. Внутри project.dependencies используй стандартный синтаксис.

Не нужно вручную продублировать все зависимости в обеих секциях без конкретной причины.

---

## 17. Poetry: выбор окружения и создание lock

Начинаем в новой оболочке, без активации стороннего окружения.

Для лаборатории явно зададим расположение venv внутри проекта через переменную конфигурации Poetry:

```bash
export POETRY_VIRTUALENVS_IN_PROJECT=true

POETRY="../.venv-poetry-tools/bin/poetry"
BASE_PYTHON="$(command -v python3)"

"$POETRY" check
"$POETRY" env use "$BASE_PYTHON"
"$POETRY" env info --path
```

Проверенный результат:

```text
All set!
Creating virtualenv course-domain-tool in /.../poetry-project/.venv
Using virtualenv: /.../poetry-project/.venv
```

Обозначение и расположение создаваемого venv зависят от настроек Poetry и текущей среды. Мы явно выбрали in-project вариант, чтобы облегчить исследование файлов. В обычной конфигурации Poetry может использовать отдельное место хранения виртуальных окружений.

Теперь:

```bash
"$POETRY" lock
```

Проверено:

```text
Updating dependencies
Resolving dependencies...

Writing lock file
```

Появляется:

```text
poetry.lock
```

Проверка соответствия lock-проекта:

```bash
"$POETRY" check --lock
```

### Содержание poetry.lock

Начальные записи:

```toml
[[package]]
name = "idna"
version = "3.22"
groups = ["main"]
```

В реальном файле указаны также описание, ограничения Python, данные о wheel/sdist и хеши, а для нужных записей — маркеры и сведения о зависимостях.

Конец lock включает служебные метаданные:

```toml
[metadata]
# lock-version
# python-versions
# content-hash
```

Поле content-hash связано с декларациями, на основании которых был создан lock; команда проверки позволяет выявить несовпадение.

Формат poetry.lock отличается от uv.lock.

В нашей лаборатории Poetry записал восемь сторонних проектов, а uv.lock содержал девять записей, включая сам course-domain-tool как editable root.

Это факт конкретных lock-форматов и релизов менеджеров, а не ошибка одного из решений.

---

## 18. Poetry sync, install и run

### Только основные зависимости

```bash
"$POETRY" sync --only main
```

Проверено:

```text
Installing dependencies from lock file
Package operations: 1 install, 0 updates, 0 removals
  - Installing idna (3.22)
Installing the current project: course-domain-tool (0.3.0)
```

Запуск:

```bash
"$POETRY" run domain-encode пример.рф
```

```text
xn--e1afmkfd.xn--p1ai
```

Проверка:

```bash
"$POETRY" run python - <<'PY'
import sys
import domain_tool
from importlib.metadata import version

print(sys.executable)
print(domain_tool.__file__)
print(version("course-domain-tool"))
print(version("idna"))
PY
```

Проверено:

```text
/.../poetry-project/.venv/bin/python
/.../poetry-project/src/domain_tool/__init__.py
0.3.0
3.22
```

Наш корневой проект установлен в editable-стиле для разработки.

### install и sync

| Poetry | Эффект |
|---|---|
| `poetry lock` | Обновляет/создаёт lock без самостоятельной установки всего проекта |
| `poetry install` | Устанавливает выбранные зависимости, используя lock при наличии |
| `poetry sync` | Синхронизирует окружение с выбранными зависимостями lock, удаляя ненужные проекты |
| `poetry run ...` | Запускает команду с выбранным окружением |

`poetry run` не следует считать обязательной автоматической синхронизацией, эквивалентной project workflow uv run. Перед запуском явно обеспечиваем нужное состояние через install/sync.

---

## 19. Extras и группы в Poetry

Установим только main плюс extra pretty:

```bash
"$POETRY" sync --only main --extras pretty

"$POETRY" run domain-encode --color пример.рф
```

Фактический результат: установлен colorama, CLI выводит ASCII-домен с ANSI-оформлением.

Затем:

```bash
"$POETRY" sync
"$POETRY" run pytest
"$POETRY" run ruff check src tests
```

В проверенном Poetry:

- colorama удалён, поскольку extra не выбран.
- Установлены test, lint и dev-зависимости.
- Тест и Ruff успешно выполнены.

```text
1 passed
All checks passed!
```

Poetry по умолчанию устанавливает main и все не объявленные optional dependency groups. В отличие от стандартного uv-проекта, это не означает, что должна выбираться только группа с именем dev: правила групп у менеджеров различаются.

Дополнительная optional группа в Poetry может задаваться через соответствующие настройки:

```toml
[dependency-groups]
docs = ["mkdocs"]

[tool.poetry.group.docs]
optional = true
```

И запрашиваться через:

```bash
poetry sync --with docs
```

Этот фрагмент описывает отдельный пример настройки, не изменение нашей основной лаборатории.

---

## 20. Poetry add и remove: изменение проектного описания

Проверяем добавление учебной зависимости в прямую группу test:

```bash
"$POETRY" add --group test "typing-extensions>=4.12,<5"
```

Проверено:

- В pyproject.toml добавлена строка требования к typing-extensions.
- Обновлён poetry.lock.
- Установлена выбранная версия.

Проверим исходную запись:

```bash
grep '^test =' pyproject.toml
```

Фактический результат Poetry 2.2.1:

```toml
test = ["pytest>=8,<9", "typing-extensions (>=4.12,<5)"]
```

Затем удаляем лабораторную зависимость:

```bash
"$POETRY" remove --group test typing-extensions
"$POETRY" check --lock
```

В эксперименте typing-extensions удалён, lock снова проверен успешно.

### Найденное ограничение Poetry 2.2.1

В нашем проекте dev состоит из включений других групп:

```toml
dev = [{ include-group = "test" }, { include-group = "lint" }]
```

Poetry 2.2.1 успешно:

- Прочитал эту структуру.
- Разрешил зависимости.
- Сформировал lock.
- Синхронизировал окружение.

Но попытка:

```bash
"$POETRY" add --group dev "typing-extensions>=4.12,<5"
```

завершилась проверенной ошибкой:

```text
'InlineTable' object has no attribute 'split'
```

Попытка remove в этой вложенной группе также дала такую ошибку.

Это ограничение обнаружено в **конкретной проверенной версии** при редактировании группы, содержащей include-group. Из него нельзя делать вывод, что все версии Poetry не поддерживают PEP 735.

Проверенный способ обойти проблему в данной лаборатории:

- Добавить зависимость в обычную группу test, которую включает dev.
- Удалить её из той же обычной группы.

Альтернативный проектный workflow — осознанно изменить декларацию группы вручную и запустить новое разрешение через poetry lock, затем проверить lock и синхронизировать окружение. Не редактируй сгенерированный poetry.lock вручную как замену корректным проектным требованиям.

---

## 21. Poetry build, артефакты и экспорт

Сборка нашего проекта:

```bash
"$POETRY" build

ls dist
```

Проверенный результат:

```text
Building course-domain-tool (0.3.0)
Building sdist
  - Built course_domain_tool-0.3.0.tar.gz
Building wheel
  - Built course_domain_tool-0.3.0-py3-none-any.whl
```

Проверим WHEEL:

```bash
"$POETRY" run python - <<'PY'
from pathlib import Path
from zipfile import ZipFile

with ZipFile(next(Path("dist").glob("*.whl"))) as z:
    print(z.read("course_domain_tool-0.3.0.dist-info/WHEEL").decode())
    print("resource present:", "domain_tool/data/defaults.json" in z.namelist())
PY
```

Фактический результат:

```text
Wheel-Version: 1.0
Generator: poetry-core 2.2.1
Root-Is-Purelib: true
Tag: py3-none-any

resource present: True
```

В uv-проекте аналогичный WHEEL был создан setuptools.

Мы получили дистрибутив одного учебного проекта через два альтернативных workflow. Они записаны в отдельных директориях. Не публикуй их как конкурирующие артефакты одной и той же версии в одном репозитории.

### Обновление и lock

В Poetry 2.2.1:

- `poetry lock` используется для актуализации lock, при возможности сохраняя выбранные версии.
- `poetry lock --regenerate` запрашивает переразрешение без сохранения прежнего решения.
- `poetry update` используется для обновления выбранного набора зависимостей с установочным workflow.
- `poetry check --lock` проверяет соответствие lock.

### Экспорт

Экспорт requirements.txt в Poetry 2.x предоставляется отдельным плагином poetry-plugin-export, если он установлен и поддерживается выбранной версией Poetry.

Не следует считать `poetry export` доступной командой в каждой стандартной установке Poetry.

В нашем тесте такой плагин не устанавливался. Мы проверили собственный poetry.lock, sync и сборку. Для экспорта используй официальную документацию плагина и следуй правилам выбора групп, extras и хешей.

---

# Часть III. Сравнение и другие менеджеры

## 22. uv и Poetry на одном проекте

Оба проекта в тесте используют:

- Python 3.12.16.
- Дистрибутив course-domain-tool 0.3.0.
- Runtime requirement idna>=3.10,<4.
- Optional extra pretty.
- Группы test, lint, dev.
- CLI domain-encode.
- JSON resource.

Оба выбрали idna 3.22 для текущего состояния индекса и требований.

Оба запустили CLI, тесты и Ruff.

Оба собрали wheel и sdist.

Это не означает, что два resolver всегда дадут идентичный lock.

### Физические отличия

| Сущность | uv-project | poetry-project |
|---|---|---|
| Декларация | pyproject.toml | pyproject.toml |
| Lock | uv.lock | poetry.lock |
| Окружение в лаборатории | .venv | .venv |
| Build backend | setuptools | poetry-core |
| Установленный импорт | domain_tool | domain_tool |
| Собственный проект установлен | Editable в проверенном сценарии | Editable-стиль в проверенном сценарии |
| CLI | domain-encode | domain-encode |
| Выпущенные форматы | wheel и sdist | wheel и sdist |
| Записи lock в нашем случае | 9, включая корневой проект | 8 сторонних проектов |

### Соответствие операций

| Ручной механизм | uv | Poetry 2.2.1 |
|---|---|---|
| Создать проект | uv init | poetry new / poetry init |
| Выбрать Python | uv --python / uv python | poetry env use |
| Создать venv | uv venv / project sync | poetry env use / install |
| Добавить требование | uv add | poetry add |
| Добавить dev dependency | uv add --dev | poetry add --group dev |
| Удалить требование | uv remove | poetry remove |
| Разрешить и записать lock | uv lock | poetry lock |
| Восстановить набор из lock | uv sync --locked | poetry sync |
| Проверить lock | uv lock --check | poetry check --lock |
| Выполнить команду | uv run | poetry run |
| Просмотреть граф | uv tree | poetry show --tree |
| Создать wheel/sdist | uv build | poetry build |
| Публикация | uv publish | poetry publish |

Таблица сопоставляет назначение, а не гарантирует одинаковые алгоритмы, параметры, побочные эффекты и поддерживаемые corner cases.

Практические критерии выбора:

- Нужны ли существующий lock и правила текущего проекта?
- Используются ли Poetry-specific метаданные или команды?
- Нужна ли автоматизация Python-версий и отдельный pip-compatible интерфейс?
- Как описаны группы и целевые платформы?
- Поддерживает ли команда используемую версию инструмента?
- Что именно требует CI и production workflow?

Не нужно менять менеджер в существующем проекте только потому, что другой инструмент имеет похожие команды. Сначала изучается совместимость и способ переноса декларации и lock.

---

## 23. PDM

PDM — Python project manager с ориентацией на pyproject.toml.

```text
pyproject.toml → resolver → pdm.lock → окружение
```

Ключевые сущности:

- pyproject.toml.
- pdm.lock.
- Выбранное Python-окружение.
- Проектные зависимости и группы.
- Backend сборки, определяемый конфигурацией проекта.

Типовые команды по официальной документации:

```bash
pdm init
pdm add requests
pdm lock
pdm sync
pdm run python main.py
pdm build
```

- pdm add меняет проектные требования.
- pdm lock формирует зафиксированное решение.
- pdm sync использует lock для установки выбранного набора.
- pdm run запускает команды в проектном контексте.

PDM поддерживает управление группами зависимостей. В документации также описаны выбор целевых сред для lock, overrides и иные параметры разрешения.

Это альтернативный project workflow, а не отдельный формат интерпретируемого Python-кода.

В этой главе PDM не устанавливался и его команды не проверялись в лаборатории. Обзор нужен, чтобы понимать место инструмента в общей архитектуре.

---

## 24. Hatch и Hatchling

Hatch — менеджер окружений, команд разработки и сборки.

Hatchling — отдельный build backend.

В главе 06 мы уже использовали:

```toml
[build-system]
requires = ["hatchling>=1.27"]
build-backend = "hatchling.build"
```

Для сборки с Hatchling не обязательно устанавливать весь Hatch CLI: frontend build или pip может вызвать backend напрямую.

Hatch позволяет дополнительно описывать именованные окружения и их команды.

Например:

```toml
[tool.hatch.envs.test]
dependencies = ["pytest>=8,<9"]

[tool.hatch.envs.test.scripts]
check = "pytest"
```

Типовые операции:

```bash
hatch env create test
hatch run test:check
hatch build
```

Схема:

```mermaid
flowchart TD
    A["Hatch"] --> B["Именованные окружения"]
    B --> C["test"]
    B --> D["lint"]
    B --> E["другие задачи"]
    A --> F["Build workflow"]
    F --> G["Hatchling/backend"]
```

Hatch полезен там, где нужно описать несколько окружений разработки, команд и сценариев тестирования.

Не следует автоматически считать Hatch тем же самым, что Poetry или uv: его возможности разрешения, фиксации и управления отдельными окружениями нужно оценивать по используемой версии, конфигурации и документации.

Hatch CLI в этой главе не запускался. Сам Hatchling backend был успешно проверен в предыдущей главе.

---

## 25. conda: другой уровень управления пакетами

Conda также создаёт окружения, но управляет не только Python-дистрибутивами.

Например, внутри conda-окружения могут находиться:

- Сам Python.
- Библиотеки Python.
- Непитоновские системные или научные библиотеки.
- Нативные зависимости из conda packages.

```mermaid
flowchart TD
    C["Conda environment"] --> P["Python"]
    C --> N["Python packages"]
    C --> L["Native libraries"]
    C --> T["Другие компоненты среды"]
```

Это отличается от обычного venv, созданного поверх уже установленного Python.

Канал conda — источник conda packages. Это не тот же формат, что PyPI wheel.

Пример для системы, где conda уже установлен и доверенный канал настроен:

```bash
conda create -n course-sci -c conda-forge python=3.12 numpy
conda activate course-sci
conda list
```

Описание среды:

```yaml
name: course-sci
channels:
  - conda-forge
dependencies:
  - python=3.12
  - numpy
```

Создание окружения из файла:

```bash
conda env create -f environment.yml
```

Снимок установленного окружения и декларация желаемой среды — разные вещи. В частности, environment.yml с диапазонами не становится автоматически полным cross-platform lock.

Для конкретных платформ существует explicit-список пакетов:

```bash
conda list --explicit
```

Conda-окружение не является контейнером и не даёт автоматической изоляции прав, сети и файловой системы ОС.

Если смешиваются conda и pip, нужно внимательно управлять владельцами установленных компонентов и проверять разрешение зависимостей. В частности, не следует считать, что любой менеджер Python-пакетов автоматически контролирует нативные зависимости conda.

Conda подходит для задач, где приложение зависит не только от Python wheel, но и от набора устанавливаемых непитоновских компонентов. Конкретный выбор workflow зависит от доступных пакетов и целевого окружения.

Conda не запускалась в лаборатории; это концептуальный обзор.

---

## 26. Как выбрать источник истины проекта

У проекта может быть:

```text
myproject/
├── pyproject.toml
├── uv.lock
├── poetry.lock
├── requirements.txt
└── .venv/
```

Это допустимая структура как временный результат сравнения, но опасно считать все файлы независимыми авторитетными описаниями одновременно.

Если команда работает через uv:

- pyproject.toml описывает вход.
- uv.lock фиксирует решение.
- venv создаётся и синхронизируется из этих данных.
- requirements может быть производным экспортом для конкретного deployment workflow.

Если команда работает через Poetry:

- pyproject.toml описывает вход.
- poetry.lock фиксирует решение.
- Poetry создаёт и управляет окружением.
- Сторонний requirements-файл также должен иметь понятное происхождение.

```mermaid
flowchart TD
    A["Выбранная декларация проекта"] --> L["Основной lock"]
    L --> V["Воспроизводимый venv"]
    L --> E["Экспорт для других инструментов"]
    E --> D["Deployment"]
```

Не создавай несколько lock-файлов и не обновляй их случайными командами разных менеджеров, если команда не определила процедуру поддержки совместимости.

При переходе между менеджерами:

1. Сохрани текущие декларации и lock в Git.
2. Определи соответствие групп, extras, sources и ограничений.
3. Создай новое разрешение в отдельной директории или ветке.
4. Сравни выбранные версии и источники артефактов.
5. Проверь новое окружение, тесты и wheel.
6. Определи, какой файл теперь считается авторитетным.

---

## 27. Диагностика менеджеров

Если менеджер запускает не тот пакет или не тот Python:

### uv

```bash
uv --version
uv lock --check
uv run --locked python -c 'import sys; print(sys.executable); print(sys.prefix)'
uv pip list --python .venv/bin/python
uv tree --locked
```

### Poetry

В нашей лаборатории:

```bash
"$POETRY" --version
"$POETRY" check --lock
"$POETRY" env info
"$POETRY" run python -c 'import sys; print(sys.executable); print(sys.prefix)'
"$POETRY" show --tree
```

### Обычный Python

```bash
.venv/bin/python - <<'PY'
import sys
import importlib.util
import importlib.metadata as m

print("executable:", sys.executable)
print("prefix:", sys.prefix)
print("base:", sys.base_prefix)

spec = importlib.util.find_spec("domain_tool")
print("spec:", spec)

print("dist:", m.version("course-domain-tool"))
PY
```

Не путай три состояния:

1. Декларация зависимости в pyproject.toml.
2. Выбранная версия в lock-файле.
3. Реально импортируемый файл данного процесса.

При расхождении нужно выяснить, на каком переходе между этими состояниями возникла ошибка.

---

## 28. Контрольные задания

### Лабораторная работа

- [ ] Создать две копии course-domain-tool.
- [ ] В первой сохранить setuptools, во второй настроить poetry-core.
- [ ] Построить uv.lock отдельно от установки.
- [ ] Исследовать формат uv.lock через tomllib.
- [ ] Создать .venv через uv sync.
- [ ] Проверить пути Python и импортированного пакета.
- [ ] Переключить runtime, dev и extra pretty.
- [ ] Доказать, что uv add изменяет pyproject.toml и lock.
- [ ] Доказать, что uv pip install не меняет их.
- [ ] Сделать exact sync после ручной установки.
- [ ] Скомпилировать requirements через uv pip compile.
- [ ] Восстановить это окружение через uv pip sync.
- [ ] Экспортировать requirements и pylock.
- [ ] Создать Poetry lock и исследовать его структуры.
- [ ] Сравнить poetry install и sync концептуально и проверить sync.
- [ ] Добавить зависимость в обычную test-группу Poetry и удалить её.
- [ ] Объяснить обнаруженное ограничение Poetry 2.2.1 с include-group.
- [ ] Запустить тест и Ruff в обоих проектах.
- [ ] Собрать wheel обоими менеджерами.
- [ ] Сравнить WHEEL / Generator и наличие JSON-ресурса.
- [ ] Сопоставить области uv, Poetry, PDM, Hatch и conda.

### Контрольные вопросы

1. Какую проблему решает менеджер проекта поверх pip и venv?
2. Чем uv add отличается от uv pip install?
3. Почему uv-окружение способно работать без pip?
4. Что хранится в uv.lock, а чего нет в обычном pyproject.toml?
5. Почему lock и реально установленный поднабор могут различаться?
6. Чем --locked отличается от --frozen?
7. Что проверяет uv lock --check?
8. Почему uv sync может удалить вручную поставленный проект?
9. Чем Poetry install отличается от Poetry sync?
10. Почему uv run и poetry run не стоит считать полностью одинаковыми?
11. Какая роль у poetry-core и Hatchling?
12. Почему одинаковые версии в lock не гарантируют одинаковые wheel?
13. Почему uv.lock нельзя просто переименовать в pylock.toml?
14. Чем conda-окружение отличается от обычного venv?
15. Что является источником истины для зависимостей выбранного workflow?
16. Зачем проверять installed state отдельно от lock?

---

## 29. Следующий этап

Теперь умеем использовать проектные менеджеры, но целевой Python пока уже установлен.

Возникают следующие вопросы:

- Как иметь Python 3.11, 3.12 и 3.14 на одной машине?
- Как shell выбирает нужную версию?
- Как инструмент привязывает проект к версии интерпретатора?
- Куда устанавливаются глобально доступные CLI-инструменты?
- Почему pipx и uvx не следует смешивать с установкой библиотек проекта?

**Следующая глава: [[08_Python_Versions_and_Tools|pyenv, uv python, pipx и uvx]].**

---

## Официальная документация

- [uv — project structure and lockfile](https://docs.astral.sh/uv/concepts/projects/layout/)
- [uv — locking and syncing](https://docs.astral.sh/uv/concepts/projects/sync/)
- [uv — managing dependencies](https://docs.astral.sh/uv/concepts/projects/dependencies/)
- [uv — CLI reference](https://docs.astral.sh/uv/reference/cli/)
- [uv — installing](https://docs.astral.sh/uv/getting-started/installation/)
- [Poetry — basic usage](https://python-poetry.org/docs/basic-usage/)
- [Poetry — managing dependencies](https://python-poetry.org/docs/managing-dependencies/)
- [Poetry — CLI](https://python-poetry.org/docs/cli/)
- [Poetry — pyproject.toml](https://python-poetry.org/docs/pyproject/)
- [Poetry export plugin](https://github.com/python-poetry/poetry-plugin-export)
- [PDM — managing dependencies](https://pdm-project.org/latest/usage/dependency/)
- [Hatch — environments](https://hatch.pypa.io/latest/environment/)
- [Conda — managing environments](https://docs.conda.io/projects/conda/en/latest/user-guide/tasks/manage-environments.html)
