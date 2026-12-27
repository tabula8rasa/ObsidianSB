---
title: "05 — pyproject.toml: паспорт Python-проекта"
tags:
  - python
  - python-engineering
  - pyproject
  - packaging
  - toml
aliases:
  - pyproject.toml
  - Python project metadata
---

# 05 — pyproject.toml: паспорт Python-проекта

[[00_Python_Engineering_Roadmap|Карта курса]] · [[04_Dependency_Resolution_and_Locks|Предыдущая глава: зависимости и lock-файлы]] · [[06_Build_and_Publish|Следующая глава: сборка и публикация]]

> [!abstract] Главный вопрос
> Как превратить директорию с несколькими Python-файлами в формально описанный проект, который инструменты способны собрать, установить, исследовать и запустить?

Ключевые эксперименты проверены на Linux, CPython 3.12.16, pip 26.3. Для лаборатории используем современный backend setuptools, структуру `src` и отдельное виртуальное окружение.

---

## 1. Почему недостаточно файлов .py и requirements.txt

В предыдущих главах мы изучили:

- Исполнение кода и систему импорта.
- Установку сторонних дистрибутивов.
- Изоляцию зависимостей через venv.
- Разрешение и фиксацию графа зависимостей.

Предположим, у нас есть:

```text
project/
├── calculator.py
├── main.py
└── requirements.txt
```

Python может исполнить `main.py`. pip может установить библиотеки из requirements.txt.

Но из этих файлов нельзя однозначно установить:

- Как называется сам проект как дистрибутив?
- Какая версия проекта выпущена?
- Какую минимальную версию Python он поддерживает?
- Какие зависимости являются обязательными для потребителя проекта?
- Какие пакеты нужно включить в устанавливаемый дистрибутив?
- Какую систему сборки использовать?
- Как создать CLI-команду после установки?
- Какие настройки применяют линтеры и тестовые инструменты?

Для этого существует стандартный файл **`pyproject.toml`**.

Важно: не `project.toml`, а `pyproject.toml`.

```mermaid
flowchart TD
    A["Исходный код"] --> D["Python-проект"]
    B["pyproject.toml"] --> D
    C["README, тесты, другие ресурсы"] --> D
    D --> E["Инструменты сборки и установки"]
    D --> F["Инструменты качества и разработки"]
```

`pyproject.toml` не является исполняемым Python-скриптом. Он содержит декларативные данные. Эти данные сами по себе не вызывают скачивание зависимостей, запуск программы или генерацию архива: действия выполняют инструменты, которые читают соответствующие разделы.

---

## 2. Что такое TOML

TOML — текстовый формат конфигурации со строгой структурой.

### Простые значения

```toml
name = "example"
enabled = true
max_count = 10
ratio = 0.5
```

Типы:

| TOML | Значение в Python |
|---|---|
| Строка | `str` |
| Логическое значение | `bool` |
| Целое число | `int` |
| Число с дробной частью | `float` |
| Массив | `list` |
| Таблица | `dict` |

TOML также поддерживает даты и время. В pyproject.toml особенно важны строки, массивы и таблицы.

### Таблицы

```toml
[project]
name = "example"
version = "0.1.0"

[tool.example]
enabled = true
```

Это соответствует вложенной структуре:

```python
{
    "project": {
        "name": "example",
        "version": "0.1.0",
    },
    "tool": {
        "example": {
            "enabled": True,
        },
    },
}
```

Точка в заголовке `[tool.example]` обозначает вложенную таблицу.

### Массивы

```toml
dependencies = [
    "idna>=3.10,<4",
    "requests>=2.32,<3",
]
```

Это список строк. Каждая строка зависимости использует синтаксис требований Python packaging, изученный в главе 04.

### Inline tables

```toml
authors = [
    { name = "Course example" },
]
```

Здесь массив содержит таблицу с полем `name`.

### Массивы таблиц

```toml
[[plugins]]
name = "plugin-a"

[[plugins]]
name = "plugin-b"
```

Это список из двух таблиц. Такой синтаксис встречается в структурированных конфигурациях, включая `pylock.toml`.

Этот пример иллюстрирует TOML. Он не добавляет новую стандартную секцию проекта с именем `plugins`.

### Строка и число — разные типы

```toml
version = "0.1.0"
```

Корректная декларация строки версии.

```toml
version = 0.1
```

TOML способен прочитать это как число, однако такая конфигурация нарушает требования к типу поля версии проекта.

Здесь две независимые проверки:

1. Синтаксис TOML.
2. Соответствие схеме конкретного инструмента или стандарта.

Синтаксически правильный TOML не обязательно является правильным pyproject.toml.

---

## 3. Как Python читает TOML на уровне объектов

Начиная с Python 3.11 стандартная библиотека содержит `tomllib`.

### Эксперимент 1 — парсинг

```bash
python3 - <<'PY'
import tomllib

source = """
[project]
name = "example"
version = "0.1.0"
dependencies = ["idna>=3.10,<4"]

[tool.example]
enabled = true
"""

data = tomllib.loads(source)

print(type(data))
print(data)
print(data["project"]["version"])
print(type(data["project"]["version"]))
print(data["tool"]["example"]["enabled"])
PY
```

Ожидаемый вывод:

```text
<class 'dict'>
{'project': {'name': 'example', 'version': '0.1.0', 'dependencies': ['idna>=3.10,<4']}, 'tool': {'example': {'enabled': True}}}
0.1.0
<class 'str'>
True
```

Чтение настоящего файла:

```python
import tomllib

with open("pyproject.toml", "rb") as f:
    data = tomllib.load(f)
```

Файл открывается в бинарном режиме для `tomllib.load()`. Сам модуль парсит TOML, но не предоставляет API записи TOML-файлов.

Важно:

- TOML-парсер создаёт словари, списки и другие Python-объекты.
- Парсер не знает, что делать с полем `dependencies`.
- Специальную семантику этого поля реализуют packaging-инструменты.
- CPython при обычном запуске `python main.py` не обязан читать pyproject.toml.

```mermaid
flowchart LR
    A["Текст pyproject.toml"] --> B["TOML parser"]
    B --> C["Python dict / list / str"]
    C --> D["Валидация структуры"]
    D --> E["Инструмент выполняет действия"]
```

---

## 4. Четыре основных блока pyproject.toml

```toml
[build-system]
# Чем собирать проект

[project]
# Метаданные и требования самого проекта

[dependency-groups]
# Отдельные наборы зависимостей для локальных задач

[tool.some_tool]
# Настройки конкретного инструмента
```

| Секция | Что описывает | Кто читает |
|---|---|---|
| `[build-system]` | Backend сборки и его первоначальные зависимости | Packaging frontend, например pip или build |
| `[project]` | Стандартизированные метаданные проекта | Build backend и связанные packaging-инструменты |
| `[dependency-groups]` | Наборы зависимостей для отдельных задач | Инструменты, поддерживающие Dependency Groups |
| `[tool.*]` | Конфигурацию определённого инструмента | Соответствующий инструмент |

Например:

```mermaid
flowchart TD
    P["pyproject.toml"] --> A["build-system"]
    P --> B["project"]
    P --> C["dependency-groups"]
    P --> D["tool.*"]
    A --> E["pip / build"]
    B --> F["Build backend"]
    C --> G["pip --group / другие менеджеры"]
    D --> H["setuptools / Ruff / pytest / mypy"]
    F --> I["Core Metadata и файлы дистрибутива"]
```

У одного инструмента может быть несколько ролей. Например, pip читает информацию о системе сборки, управляет установкой и поддерживает dependency groups. Backend интерпретирует стандартные метаданные и собственные настройки.

Отсутствие pyproject.toml не означает, что Python вообще не может выполнить исходный код. Но для современного пакуемого проекта мы явно задаём описание системы сборки и метаданные.

---

## 5. PEP 518, PEP 517, PEP 621 и другие стандарты

pyproject.toml объединяет несколько отдельных идей.

| Стандарт | Что стандартизирует |
|---|---|
| PEP 518 | Декларацию необходимых компонентов системы сборки. |
| PEP 517 | Интерфейс между frontend и build backend. |
| PEP 621 | Стандартные метаданные проекта в `[project]`. |
| PEP 660 | Интерфейс для editable installations. |
| PEP 735 | Dependency Groups. |
| PEP 639 | Современное описание лицензий и файлов лицензий. |
| PEP 508 | Синтаксис требований к зависимостям. |
| PEP 440 | Правила версий и ограничений. |
| PEP 751 | Структурированный lock-файл pylock.toml. |

Это не список обязательных строк, которые нужно переписывать в каждый проект. Это стандарты разных частей Python packaging.

---

## 6. Создаём полноценный учебный проект

В этой главе не будем вручную рисовать отдельный wheel, как в лаборатории resolver.

Создадим исходный проект и поручим обработку метаданных backend setuptools.

### Структура

```text
05-pyproject/
├── pyproject.toml
├── README.md
├── src/
│   └── domain_tool/
│       ├── __init__.py
│       └── cli.py
└── tests/
    └── test_domain.py
```

Назначение проекта: преобразовывать Unicode-доменные имена в ASCII-соответствие через idna.

Название дистрибутива:

```text
course-domain-tool
```

Имя импортируемого пакета:

```text
domain_tool
```

Имя CLI-команды:

```text
domain-encode
```

Это три независимых имени с разными ролями.

> [!note]
> Проект предназначен для локальной лаборатории. Не публикуй его на PyPI. URL в примере — демонстрационная заглушка.

### Подготовка

```bash
mkdir -p ~/python-engineering/05-pyproject
cd ~/python-engineering/05-pyproject

mkdir -p src/domain_tool tests
```

Создай `README.md`:

```markdown
# Course domain tool

A local example used to study Python project metadata and packaging.
```

Создай `src/domain_tool/__init__.py`:

```python
import idna


def encode_domain(value: str) -> str:
    return idna.encode(value).decode("ascii")
```

Создай `src/domain_tool/cli.py`:

```python
import argparse
from domain_tool import encode_domain


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("domain")
    parser.add_argument("--color", action="store_true")
    args = parser.parse_args()

    result = encode_domain(args.domain)

    if args.color:
        try:
            from colorama import Fore, Style
        except ImportError:
            parser.error("Install the pretty extra to use --color")

        result = Fore.GREEN + result + Style.RESET_ALL

    print(result)
    return 0
```

Создай `tests/test_domain.py`:

```python
from domain_tool import encode_domain


def test_encode_domain():
    assert encode_domain("пример.рф") == "xn--e1afmkfd.xn--p1ai"
```

Сейчас у нас есть исходный код, тест и README. Нет ни setup.py, ни setup.cfg. 

Теперь создаём описание проекта.

---

## 7. Полный pyproject.toml лаборатории

Создай файл со следующим содержимым:

```toml
[build-system]
requires = ["setuptools>=77.0.3"]
build-backend = "setuptools.build_meta"

[project]
name = "course-domain-tool"
version = "0.1.0"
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

[project.urls]
Repository = "https://example.org/course-domain-tool"

[dependency-groups]
test = ["pytest>=8,<9"]
lint = ["ruff>=0.8,<1"]
dev = [{ include-group = "test" }, { include-group = "lint" }]

[tool.setuptools.packages.find]
where = ["src"]

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-q"

[tool.ruff]
line-length = 88
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F"]
```

Пока не устанавливай проект. Сначала поймём назначение каждой части.

---

## 8. [build-system]: кто и чем собирает проект

```toml
[build-system]
requires = ["setuptools>=77.0.3"]
build-backend = "setuptools.build_meta"
```

Раздел предназначен для инструментов построения дистрибутивов.

### requires

```toml
requires = ["setuptools>=77.0.3"]
```

Список первоначальных зависимостей, необходимых для работы системы сборки.

Это не зависимости самого приложения при исполнении. Они нужны инструменту, который преобразует исходные файлы в устанавливаемый дистрибутив.

### build-backend

```toml
build-backend = "setuptools.build_meta"
```

Строка указывает на объект backend в терминах стандарта PEP 517. Для данной записи frontend использует модуль `setuptools.build_meta`.

Frontend — инструмент, управляющий процессом сборки, например Python-модуль build или pip.

Backend — конкретная реализация сборки, например setuptools, Hatchling или Flit.

```mermaid
flowchart LR
    A["pip / build: frontend"] --> B["Читает build-system"]
    B --> C["Подготовка build requirements"]
    C --> D["Импорт backend"]
    D --> E["Вызов hooks"]
    E --> F["Дистрибутив"]
```

PEP 517 определяет hooks для взаимодействия, включая:

- Получение дополнительных требований к сборке wheel.
- Сборку wheel.
- Сборку sdist.
- Подготовку метаданных для wheel, если backend реализует этот hook.

Если hook подготовки метаданных отсутствует, frontend может получить метаданные через сборку wheel в соответствии с интерфейсом.

Подробно изучим реальные операции сборки в главе 06.

### Три примера систем сборки

Setuptools:

```toml
[build-system]
requires = ["setuptools>=77.0.3"]
build-backend = "setuptools.build_meta"
```

Hatchling:

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```

Flit:

```toml
[build-system]
requires = ["flit_core>=3.12,<4"]
build-backend = "flit_core.buildapi"
```

Это альтернативные конфигурации, а не три блока для одного файла.

Замена backend требует проверить его правила определения пакетов, ресурсов и динамических метаданных. Нельзя автоматически считать, что секция `[tool.setuptools]` будет понята Hatchling или Flit.

### backend-path

PEP 517 также поддерживает `backend-path` для специального сценария backend, расположенного внутри исходного проекта.

Для обычного проекта с опубликованным setuptools, Hatchling или Flit этот ключ не нужен.

---

## 9. Build dependencies и runtime dependencies

В нашем проекте:

```toml
[build-system]
requires = ["setuptools>=77.0.3"]

[project]
dependencies = ["idna>=3.10,<4"]
```

Различие принципиальное:

| Build dependencies | Runtime dependencies |
|---|---|
| Нужны для подготовки или сборки дистрибутива | Нужны установленному проекту при работе |
| setuptools | idna |
| Описаны в build-system.requires и дополнительных требованиях backend | Описаны в project.dependencies |
| При стандартной изолированной сборке pip устанавливает их в build environment | Устанавливаются в целевое Python-окружение |
| Не становятся автоматически зависимостями установленного проекта | Переходят в Core Metadata как Requires-Dist |

```mermaid
flowchart TD
    P["Исходный проект"] --> B["Build environment"]
    B --> S["setuptools"]
    S --> W["wheel course-domain-tool"]
    W --> T["Целевое окружение"]
    T --> A["course-domain-tool"]
    T --> I["idna"]
```

В стандартном процессе pip создаёт изолированную среду сборки. Это не обязательно оформлено как обычная папка, которую пользователь активирует через `source`. Это временная инфраструктура frontend для выполнения backend с нужными build requirements.

Параметр `--no-build-isolation` отключает такую подготовку. При его использовании пользователь сам обеспечивает необходимые build dependencies.

Не используем этот параметр как универсальный способ исправления ошибок сборки.

---

## 10. [project]: стандартизированные метаданные

```toml
[project]
name = "course-domain-tool"
version = "0.1.0"
description = "A small course project for encoding domain names"
readme = "README.md"
requires-python = ">=3.11"
authors = [{ name = "Course example" }]
keywords = ["idna", "domain"]
classifiers = ["Programming Language :: Python :: 3"]
dependencies = ["idna>=3.10,<4"]
```

### name — имя дистрибутива

```toml
name = "course-domain-tool"
```

Используется:

- В индексе дистрибутивов.
- В командах pip.
- В Core Metadata.
- В именах построенных архивов и установленных метаданных после нормализации.

Это не инструкция Python импортировать модуль с таким же именем.

Наш пример:

```text
distribution: course-domain-tool
import:       domain_tool
```

### version — версия проекта

```toml
version = "0.1.0"
```

Версия описывает релиз дистрибутива. Она обязана соответствовать поддерживаемым правилам версий Python packaging.

Сама по себе запись не создаёт атрибут `domain_tool.__version__`. Позже проверим установленную версию через `importlib.metadata.version()`.

### description и readme

```toml
description = "A small course project for encoding domain names"
readme = "README.md"
```

- description — короткое описание проекта.
- readme — источник полного описания с определённым форматом содержимого.

Альтернативная явная форма:

```toml
readme = { file = "README.md", content-type = "text/markdown" }
```

Файл README должен быть доступен backend при обработке исходного проекта.

### requires-python

```toml
requires-python = ">=3.11"
```

Декларирует поддерживаемый диапазон Python.

Это:

- Ограничение для resolver и инструментов установки.
- Источник Core Metadata `Requires-Python`.

Это не функция скачивания или автоматической установки нового интерпретатора. Обычный pip не меняет версию запускающего его Python только из-за такого поля.

### authors, maintainers, keywords и classifiers

Описывают авторство, сопровождающих, ключевые слова и категории проекта. 

Классификатор `Programming Language :: Python :: 3` не заменяет `requires-python`.

### urls

```toml
[project.urls]
Repository = "https://example.org/course-domain-tool"
```

Словарь именованных ссылок. В нашем примере URL исключительно демонстрационный.

### Лицензирование

Современные стандартизированные поля поддерживают SPDX-выражение лицензии и список файлов:

```toml
license = "MIT"
license-files = ["LICENSE*"]
```

Это пример синтаксиса, а не назначение лицензии нашему учебному проекту. У реального проекта указываются фактически применимая лицензия и существующие лицензионные файлы. Старые формы `license = { file = ... }` и `license = { text = ... }` объявлены устаревшими в современном стандарте.

### Обязательность метаданных

Для проекта, использующего стандартную секцию `[project]`:

- `name` должен быть объявлен статически.
- `version` должен быть объявлен либо статически, либо через `dynamic`.
- Остальные поля задаются согласно требованиям проекта и стандарта.

---

## 11. [project.dependencies]: декларация прямых требований

```toml
dependencies = [
    "idna>=3.10,<4",
]
```

Это стандартный список требований PEP 508.

Мы явно декларируем, что установленному проекту нужен idna.

Затем backend переносит это требование в Core Metadata:

```text
Requires-Dist: idna<4,>=3.10
```

Порядок частей диапазона в нормализованном метаданном может отличаться от исходной записи; смысл ограничения сохраняется.

Когда pip устанавливает данный дистрибутив, resolver читает `Requires-Dist` и выбирает совместимый idna.

Что не следует помещать сюда:

- Команды shell.
- Опции pip вида `--index-url`.
- Ссылку на requirements через `-r requirements.txt`.
- Список всех случайно установленных проектов из pip freeze.
- Build dependencies только потому, что они нужны backend.

### Декларация и lock — разные уровни

```toml
# pyproject.toml
dependencies = ["idna>=3.10,<4"]
```

```text
# Результат конкретного разрешения
idna==3.10
```

В первом файле выражена политика совместимых версий, во втором — выбор определённой версии.

Библиотека может декларировать диапазоны совместимости, а разработчик приложения — фиксировать разрешённый набор через lock-файл или хешированные requirements. Эти задачи не требуют, чтобы оба файла дословно совпадали.

---

## 12. [project.optional-dependencies]: extras

```toml
[project.optional-dependencies]
pretty = ["colorama>=0.4.6,<1"]
```

Объявляется extra с именем pretty.

Потребитель локального проекта может запросить:

```bash
.venv/bin/python -m pip install ".[pretty]"
```

Если бы проект был опубликован, форма требования выглядела бы как:

```text
course-domain-tool[pretty]
```

Мы его не публикуем.

В результате:

- Устанавливаются обязательные зависимости.
- Дополнительно учитываются зависимости extra pretty.
- Основной код проекта остаётся тем же дистрибутивом.

В метаданных:

```text
Provides-Extra: pretty
Requires-Dist: colorama<1,>=0.4.6; extra == "pretty"
```

В нашем коде `colorama` импортируется только при использовании `--color`. Поэтому основной сценарий не зависит от установки optional extra.

> [!important]
> Extra — часть публичной декларации зависимостей проекта. Он становится доступным потребителям установленного дистрибутива через его метаданные.

---

## 13. [dependency-groups]: локальные наборы зависимостей

```toml
[dependency-groups]
test = ["pytest>=8,<9"]
lint = ["ruff>=0.8,<1"]
dev = [{ include-group = "test" }, { include-group = "lint" }]
```

В отличие от extras, Dependency Groups предназначены для наборов зависимостей, которые не требуется превращать в публичные метаданные установленного дистрибутива.

В нашем случае:

- test — зависимости для тестирования.
- lint — зависимости для проверки кода.
- dev — включает обе группы.

```mermaid
flowchart TD
    D["dev"] --> T["test"]
    D --> L["lint"]
    T --> P["pytest"]
    L --> R["Ruff"]
```

`include-group` разворачивает содержимое другой группы. Стандарт запрещает циклические включения.

### Установка группы через pip

Поддержка `--group` введена в pip 25.1. Проверенный pip 26.3 принимает:

```bash
.venv/bin/python -m pip install --group test
.venv/bin/python -m pip install --group lint
.venv/bin/python -m pip install --group dev
```

Если не указан путь к файлу, команда читает pyproject.toml из текущей рабочей директории.

Форма с явным путём:

```bash
.venv/bin/python -m pip install --group './pyproject.toml:dev'
```

Команда установки группы сама по себе не требует установки собственного проекта и его обычных зависимостей. Если нужны и проект, и группа, обе задачи необходимо задать.

```bash
.venv/bin/python -m pip install . --group dev
```

### Extras и dependency groups: сравнение

| Характеристика | Optional dependencies | Dependency groups |
|---|---|---|
| Секция | `[project.optional-dependencies]` | `[dependency-groups]` |
| Пример | pretty | dev, test, lint |
| Публичный extra дистрибутива | Да | Нет |
| Декларации Requires-Dist с extra marker | Да | Не добавляются группой автоматически |
| Запрос | `pip install ".[pretty]"` | `pip install --group dev` |
| Назначение | Дополнительные возможности потребителя | Наборы зависимостей для отдельных workflow |

Группы — не lock-файлы. В них также могут присутствовать диапазоны, которые требуется разрешить и зафиксировать.

---

## 14. [project.scripts]: как приложение получает CLI-команду

```toml
[project.scripts]
domain-encode = "domain_tool.cli:main"
```

Левая часть:

```text
domain-encode
```

Имя создаваемой команды.

Правая часть:

```text
domain_tool.cli:main
```

Смысл: загрузить модуль `domain_tool.cli`, получить вызываемый объект `main`.

В исходном коде:

```python
def main() -> int:
    ...
    return 0
```

Сборка проекта создаёт метаданные entry point. При установке инструментарий создаёт соответствующий CLI-launcher для окружения.

```mermaid
flowchart TD
    A["project.scripts"] --> B["Entry point metadata"]
    B --> C["Установка wheel"]
    C --> D[".venv/bin/domain-encode"]
    D --> E["Импорт domain_tool.cli"]
    E --> F["Вызов main()"]
```

Не нужно вручную писать shell-скрипт в `.venv/bin`. Установщик формирует launcher из entry point.

Существуют также `[project.gui-scripts]` для GUI entry points и `[project.entry-points."<group>"]` для именованных групп плагинов. Это механизм обнаружения callable и компонентов приложения, а не инструкция CPython исполнить каждую запись автоматически при запуске.

В следующей главе исследуем, как CLI entry points попадают в wheel и как выглядит сгенерированная команда.

---

## 15. [tool.*]: конфигурация конкретных инструментов

Содержимое этой части не является общей метаинформацией проекта.

### setuptools: обнаружение пакетов

```toml
[tool.setuptools.packages.find]
where = ["src"]
```

Мы используем src layout:

```text
project/
└── src/
    └── domain_tool/
        ├── __init__.py
        └── cli.py
```

Раздел сообщает setuptools, где искать импортируемые пакеты, которые нужно включить в дистрибутив.

Можно использовать более подробные настройки отбора пакетов, например include и exclude, согласно документации setuptools.

Отдельно:

- `project.name` описывает имя дистрибутива.
- `tool.setuptools.packages.find` участвует в обнаружении исходных пакетов.
- `sys.path` относится к текущему процессу Python.

Установочный backend не обязан добавлять всякую произвольную директорию исходного проекта в будущие пути поиска. Его задача — сформировать корректный дистрибутив.

### pytest: настройки запуска тестов

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-q"
```

Это конфигурация pytest:

- `testpaths` — откуда начинать поиск тестов.
- `addopts` — дополнительные параметры запуска.

Мы используем pytest 8.x, для которого эта форма поддерживается.

Наличие данного блока не устанавливает pytest.

В нашем проекте pytest указан в dependency group test.

### Ruff: настройки проверок

```toml
[tool.ruff]
line-length = 88
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F"]
```

Это настройки Ruff:

- Максимальная целевая длина строки для соответствующих правил и форматирования.
- Целевая версия синтаксиса Python.
- Группы правил lint-проверки.

Поле target-version инструмента не меняет версию Python, установленную на машине.

Ruff читает свои параметры. pip не запускает линтер из-за наличия секции `[tool.ruff]`.

### Прочие инструменты

Примеры отдельных пространств конфигурации:

```toml
[tool.mypy]
# параметры проверки типов

[tool.black]
# параметры форматирования

[tool.coverage.run]
# параметры измерения покрытия
```

Эти блоки иллюстрируют namespaces инструментов; их конкретные ключи и поддерживаемые значения определяются документацией соответствующего инструмента, а не PEP 621.

---

## 16. Статические и динамические метаданные

До сих пор:

```toml
[project]
name = "course-domain-tool"
version = "0.1.0"
```

Версия задана статически.

Иногда версия хранится в исходном файле или вычисляется по информации системы контроля версий. Тогда поле можно объявить динамическим.

### Пример с setuptools

```toml
[project]
name = "course-domain-tool"
dynamic = ["version"]

[tool.setuptools.dynamic]
version = { attr = "domain_tool._version.__version__" }
```

В отдельном файле:

```python
# src/domain_tool/_version.py
__version__ = "0.2.0"
```

Backend читает указанное значение и формирует итоговую версию пакета.

Важно:

- `dynamic` — стандартная декларация того, какие поля должен заполнить backend.
- `tool.setuptools.dynamic` — специфичная для setuptools конфигурация источника данных.
- Имя проекта нельзя объявлять динамическим полем.
- Нельзя задавать одно и то же поле одновременно статически и через dynamic.
- Само добавление поля в `dynamic` не объясняет backend, откуда брать значение.

### Практика в отдельной копии

Не меняем исходную лабораторию с версией 0.1.0.

```bash
mkdir -p ../05-pyproject-dynamic
cp -r pyproject.toml README.md src tests ../05-pyproject-dynamic/
cd ../05-pyproject-dynamic
```

В copied pyproject.toml:

1. Замени строку `version = "0.1.0"` на `dynamic = ["version"]`.
2. Добавь в конец:

```toml
[tool.setuptools.dynamic]
version = { attr = "domain_tool._version.__version__" }
```

Создай файл:

```bash
printf '__version__ = "0.2.0"\n' > src/domain_tool/_version.py

python3 -m venv .venv
.venv/bin/python -m pip install \
  --dry-run --ignore-installed --no-deps \
  --report dynamic.json .
```

Здесь backend устанавливает необходимые build dependencies в стандартном режиме изолированной сборки.

Проверь выбранную версию:

```bash
.venv/bin/python - <<'PY'
import json

with open("dynamic.json", encoding="utf-8") as f:
    report = json.load(f)

for item in report["install"]:
    print(item["metadata"]["name"], item["metadata"]["version"])
PY
```

Ожидаемый результат на основе проверенного эксперимента с backend setuptools:

```text
course-domain-tool 0.2.0
```

Динамическая версия 0.2.0 проверена и с доступным локальным setuptools, и в стандартном изолированном build-процессе.

Вернись в основной проект:

```bash
cd ../05-pyproject
```

---

## 17. Практика: что реально делает pip install .

Вернёмся к проекту версии 0.1.0.

Создаём новое окружение:

```bash
python3 -m venv .venv
```

Проверим, доступен ли наш пакет для импорта до установки:

```bash
.venv/bin/python - <<'PY'
import importlib.util

print(importlib.util.find_spec("domain_tool"))
PY
```

Проверенный результат в новом окружении:

```text
None
```

Почему?

Наш импортируемый пакет расположен в src/domain_tool. Само нахождение в корневой папке проекта не добавляет её поддиректорию src в sys.path.

Именно это важный эффект src layout: он разделяет исходное дерево и установленный импортируемый пакет.

Теперь:

```bash
.venv/bin/python -m pip install .
```

Точка означает текущую директорию, которую pip рассматривает как локальный проект.

Проверенный сокращённый ход установки:

```text
Processing ./.
Installing build dependencies: started
Installing build dependencies: finished with status 'done'
Getting requirements to build wheel: started
Preparing metadata (pyproject.toml): started
Preparing metadata (pyproject.toml): finished with status 'done'
Collecting idna<4,>=3.10
Building wheels for collected packages: course-domain-tool
Building wheel for course-domain-tool (pyproject.toml): finished
Successfully installed course-domain-tool-0.1.0 idna-...
```

Конкретную выбранную версию idna определяет resolver с учётом состояния источников и доступных кандидатов.

### Проследим путь данных

```mermaid
flowchart TD
    A["pip install ."] --> B["Локальный исходный проект"]
    B --> C["Чтение build-system"]
    C --> D["Подготовка setuptools"]
    D --> E["Обработка project и tool.setuptools"]
    E --> F["Core Metadata"]
    F --> G["Resolver читает Requires-Dist"]
    E --> H["Создаётся wheel"]
    G --> I["Выбор idna"]
    H --> J["Установка проекта"]
    I --> J
    J --> K["site-packages и .dist-info"]
    J --> L[".venv/bin/domain-encode"]
```

Это логическая схема успешного процесса, а не гарантия точного порядка внутренних сетевых и файловых операций.

### Проверить результат

```bash
.venv/bin/python - <<'PY'
import domain_tool
from importlib.metadata import version

print(domain_tool.__file__)
print(version("course-domain-tool"))
print(domain_tool.encode_domain("пример.рф"))
PY
```

Проверенный вывод:

```text
/.../05-pyproject/.venv/lib/python3.12/site-packages/domain_tool/__init__.py
0.1.0
xn--e1afmkfd.xn--p1ai
```

Теперь собственный исходный проект превратился в установленный дистрибутив.

### Проверка CLI

```bash
.venv/bin/domain-encode пример.рф
```

Результат:

```text
xn--e1afmkfd.xn--p1ai
```

Не требовалось напрямую исполнять src/domain_tool/cli.py.

### Проверка разделения build и runtime

```bash
.venv/bin/python -m pip list
```

В чистом CPython 3.12 venv после стандартной установки проекта в нашей проверке setuptools не оказался установлен в целевую среду.

Временно доступный backend был использован на стадии сборки, а idna стал runtime-зависимостью.

---

## 18. Что именно из pyproject.toml попало в установленный проект

Читаем установленную Core Metadata стандартной библиотекой:

```bash
.venv/bin/python - <<'PY'
from importlib import metadata

dist = metadata.distribution("course-domain-tool")

for key in (
    "Name",
    "Version",
    "Summary",
    "Requires-Python",
    "Requires-Dist",
    "Provides-Extra",
):
    print(key, ":", dist.metadata.get_all(key))

print("\nENTRY POINTS:")
print(dist.read_text("entry_points.txt"))

print("\nDIRECT URL:")
print(dist.read_text("direct_url.json"))
PY
```

Проверенные ключевые результаты:

```text
Name : ['course-domain-tool']
Version : ['0.1.0']
Requires-Python : ['>=3.11']
Requires-Dist : ['idna<4,>=3.10', 'colorama<1,>=0.4.6; extra == "pretty"']
Provides-Extra : ['pretty']

ENTRY POINTS:
[console_scripts]
domain-encode = domain_tool.cli:main
```

Для локальной установки из директории в нашей проверке создан direct_url.json со ссылкой file:// на исходный проект.

### Прямое соответствие конфигурации и метаданных

| pyproject.toml | Установленный результат |
|---|---|
| `project.name` | `Name` |
| `project.version` | `Version` |
| `project.description` | `Summary` |
| `project.readme` | Описание и соответствующие метаданные формата |
| `project.requires-python` | `Requires-Python` |
| `project.dependencies` | `Requires-Dist` |
| `project.optional-dependencies` | `Provides-Extra` и условные `Requires-Dist` |
| `project.scripts` | Entry point metadata, CLI-обёртка после установки |
| `dependency-groups` | Не объявляются установленными extra автоматически |
| `tool.ruff` | Настройки Ruff, не Core Metadata |
| `tool.setuptools` | Влияет на обработку проекта backend |

Изучим физические файлы:

```bash
find .venv/lib -type d -name 'course_domain_tool-*.dist-info'
```

В CPython 3.12:

```bash
cat .venv/lib/python3.12/site-packages/course_domain_tool-0.1.0.dist-info/METADATA

cat .venv/lib/python3.12/site-packages/course_domain_tool-0.1.0.dist-info/entry_points.txt
```

При другой версии Python используй путь, полученный через sysconfig:

```bash
.venv/bin/python -c 'import sysconfig; print(sysconfig.get_path("purelib"))'
```

Именно здесь соединяются главы 02 и 05: backend сформировал метаданные из деклараций проекта, а pip установил файлы дистрибутива.

---

## 19. Практика: extras и группы действительно разные

### Эксперимент 2 — обычная установка

До установки extra выполни:

```bash
.venv/bin/domain-encode --color пример.рф
```

При отсутствии colorama CLI сообщит, что требуется pretty extra. Основная команда без `--color` работает.

### Эксперимент 3 — запрос extra

```bash
.venv/bin/python -m pip install ".[pretty]"

.venv/bin/domain-encode --color пример.рф

.venv/bin/python -m pip show colorama
```

В проверенном окружении установлен colorama 0.4.6, а команда выводит ASCII-домен с ANSI-оформлением:

```text
xn--e1afmkfd.xn--p1ai
```

В терминале с поддержкой ANSI текст окрашен.

### Эксперимент 4 — установка группы dev

```bash
.venv/bin/python -m pip install --group dev

.venv/bin/python -m pytest
.venv/bin/ruff check src tests
```

Проверенный результат:

```text
. [100%]
1 passed
All checks passed!
```

На практике проверены pytest 8.4.2 и Ruff 0.17.8; время выполнения тестов зависит от среды.

Проверь, что установлены инструменты:

```bash
.venv/bin/python -m pip show pytest ruff
```

И снова просмотри Core Metadata собственного проекта:

```bash
.venv/bin/python - <<'PY'
from importlib.metadata import metadata

print(metadata("course-domain-tool").get_all("Requires-Dist"))
```

Результат всё ещё включает только idna и условный colorama extra.

pytest и Ruff установлены для локального workflow, но не стали публичными runtime-зависимостями course-domain-tool.

---

## 20. Как pyproject.toml связывается с venv и lock-файлом

Теперь появляется целостная структура проекта:

```text
project/
├── pyproject.toml
├── README.md
├── requirements.txt / pylock.toml / lock инструмента
├── .venv/
├── src/
└── tests/
```

| Сущность | Роль |
|---|---|
| pyproject.toml | Декларация самого проекта и его требований |
| requirements.in | Альтернативный или дополнительный источник входных требований |
| requirements.txt с фиксированными версиями | Практический зафиксированный набор для pip |
| pylock.toml | Структурированный lock с выбранными артефактами |
| .venv | Реальный набор установленных файлов и конфигурация интерпретатора |
| wheel | Устанавливаемый артефакт проекта |
| sdist | Исходный артефакт для сборки |

```mermaid
flowchart TD
    P["pyproject.toml: требования проекта"] --> R["Dependency resolver"]
    C["Условия Python и платформы"] --> R
    R --> L["Lock / фиксированные требования"]
    P --> B["Build backend"]
    B --> W["Wheel проекта"]
    L --> I["Установка"]
    W --> I
    I --> V["venv"]
    V --> X["Python-приложение"]
```

В реальном проекте менеджер workflow способен объединить эти шаги, но концептуально они остаются разными.

В зависимости от инструмента требования для разрешения могут читаться непосредственно из pyproject.toml. Например, pip-tools поддерживает компиляцию зависимостей из стандартных метаданных проекта; при этом параметры групп, extras и обновления необходимо выбирать явно согласно нужному workflow.

Не стоит вручную дублировать один и тот же список прямых требований в нескольких несвязанных файлах без понятного правила синхронизации.

---

## 21. Ошибки, которые теперь можно диагностировать

### 1. TOML не парсится

Симптом: ошибка TOML parser.

Проверка:

```bash
python3 - <<'PY'
import tomllib

with open("pyproject.toml", "rb") as f:
    print(tomllib.load(f).keys())
PY
```

Ищи пропущенные кавычки, запятые, конфликтующие определения таблиц.

### 2. TOML корректен, но метаданные некорректны

Например:

```toml
[project]
name = "example"
version = 0.1
```

Парсинг числа выполнится, но packaging-схема требует строковую версию.

### 3. Ошибка build dependencies

Например, frontend не может получить указанный backend либо версию его зависимости.

Проверяем:

```toml
[build-system]
requires = ["setuptools>=77.0.3"]
build-backend = "setuptools.build_meta"
```

Затем доступный индекс, Python, требования backend и лог установки.

### 4. Проект установлен, но import не работает

Проверяем имя импортируемого пакета и обнаружение файлов.

```bash
.venv/bin/python -m pip show -f course-domain-tool

.venv/bin/python -c 'import importlib.util; print(importlib.util.find_spec("domain_tool"))'
```

Если ошибка в правилах обнаружения пакетов, установленный дистрибутив может существовать, но соответствующие исходные файлы не окажутся внутри него.

### 5. CLI-команда не появилась

Проверяем:

```bash
.venv/bin/python - <<'PY'
from importlib.metadata import distribution

d = distribution("course-domain-tool")
print(d.read_text("entry_points.txt"))
PY

ls .venv/bin/domain-encode
```

Затем проверяем имя команды, запись `module:callable` и выбранное окружение.

### 6. Изменение pyproject.toml не отразилось на уже установленном пакете

Редактирование исходной конфигурации не переписывает автоматически `.dist-info` в существующей установке.

Необходим повторный шаг установки или пересборки с учётом того, что именно изменилось. Editable-установку и её границы рассмотрим на следующем этапе.

### 7. pytest/Ruff не установлен при наличии настроек

Секция tool не является зависимостью. Нужно установить соответствующий инструмент либо dependency group.

---

## 22. Лабораторная работа

- [ ] Прочитать TOML через tomllib и вывести типы объектов.
- [ ] Создать проект с src layout.
- [ ] Объяснить разницу между distribution name, import name и CLI name.
- [ ] Разобрать каждую секцию pyproject.toml.
- [ ] Проверить, что пакет не импортируется до установки в чистом venv.
- [ ] Установить собственный проект через pip install .
- [ ] Проследить установку build dependencies по логу pip.
- [ ] Найти физически установленные файлы.
- [ ] Прочитать Core Metadata и entry_points.txt.
- [ ] Подтвердить вывод CLI domain-encode.
- [ ] Установить optional extra pretty.
- [ ] Установить dependency group dev.
- [ ] Запустить тесты и Ruff.
- [ ] Проверить, что pytest и Ruff не стали Requires-Dist проекта.
- [ ] Создать отдельную копию проекта с динамической версией.
- [ ] Подтвердить формирование версии 0.2.0 через установочный отчёт.
- [ ] Нарисовать собственную схему связи pyproject.toml, wheel, lock-файла и venv.

### Контрольные вопросы

1. Что представляет собой pyproject.toml на уровне файлов и Python-объектов?
2. Почему наличие pyproject.toml не означает автоматическое исполнение программы?
3. Какие четыре основных блока файла встречаются в современном Python packaging?
4. Каковы роли frontend и backend?
5. Чем build-system.requires отличается от project.dependencies?
6. Зачем нужен Requires-Python?
7. Чем distribution name отличается от import package?
8. Почему optional extra попадает в метаданные дистрибутива, а dependency group — нет?
9. Почему конфигурация pytest не устанавливает pytest?
10. Что значит запись вида `domain_tool.cli:main`?
11. Что делает src layout?
12. Почему нельзя одновременно статически объявлять поле и помещать его в dynamic?
13. Когда setuptools считывает версию из исходного модуля?
14. Как project.dependencies превращается в Requires-Dist?
15. Почему pyproject.toml сам по себе не является lock-файлом?
16. Почему после изменения исходных метаданных может потребоваться переустановка?

---

## 23. Следующий этап

На этом этапе мы создали настоящий Python-проект:

```text
Исходный код + pyproject.toml
          ↓
      pip install .
          ↓
    Установленный пакет
```

Но пока сборка происходила внутри pip. Мы увидели её стадии со стороны установки, не сохранив артефакты специально для доставки.

В следующей главе разберём это отдельно:

- Явный запуск build frontend.
- Построение sdist и wheel.
- Структуру реально созданных архивов.
- Настройки setuptools и Hatchling.
- Проверку артефактов.
- Обычную и editable-установку.
- Entry points и сгенерированные launcher-скрипты.
- TestPyPI, PyPI и twine.

**Следующий этап: [[06_Build_and_Publish|Сборка и публикация Python-проектов]].**

---

## Официальные спецификации и документация

- [Writing your pyproject.toml — Python Packaging User Guide](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/)
- [pyproject.toml specification](https://packaging.python.org/en/latest/specifications/pyproject-toml/)
- [PEP 517 — Build backend interface](https://peps.python.org/pep-0517/)
- [PEP 518 — Build system requirements](https://peps.python.org/pep-0518/)
- [PEP 621 — Project metadata](https://peps.python.org/pep-0621/)
- [Dependency Groups — PEP 735](https://packaging.python.org/en/latest/specifications/dependency-groups/)
- [Setuptools configuration using pyproject.toml](https://setuptools.pypa.io/en/latest/userguide/pyproject_config.html)
- [Core Metadata](https://packaging.python.org/en/latest/specifications/core-metadata/)
- [Entry points specification](https://packaging.python.org/en/latest/specifications/entry-points/)
- [pip — Dependency Groups](https://pip.pypa.io/en/stable/user_guide/#dependency-groups)
- [tomllib](https://docs.python.org/3.12/library/tomllib.html)
