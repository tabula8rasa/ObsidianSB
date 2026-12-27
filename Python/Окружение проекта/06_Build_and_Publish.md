---
title: "06 — Сборка, установка и публикация Python-проектов"
tags:
  - python
  - python-engineering
  - packaging
  - build
  - wheel
  - sdist
  - pypi
aliases:
  - Build and publish
  - Python packaging and distribution
---

# 06 — Сборка и публикация Python-проектов

[[00_Python_Engineering_Roadmap|Карта курса]] · [[05_Pyproject_TOML|Предыдущая глава: pyproject.toml]] · [[07_Uv_Poetry_and_Project_Managers|Следующая глава: uv и Poetry]]

> [!abstract] Главный вопрос
> Как исходное дерево проекта превращается в два стандартизированных архива, каким образом эти архивы устанавливаются и как другой разработчик получает возможность использовать выпущенную версию проекта?

Ключевые эксперименты проверены на Linux, CPython 3.12.16, pip 26.3, build 1.6.1, twine 7.0.0. Проверены backend setuptools 84.2.1 и Hatchling 1.33.0.

Проект используется **только локально**. Публикация в PyPI или TestPyPI в рамках проверок не выполнялась.

---

## 1. Где мы находимся в общей архитектуре

В предыдущих главах:

1. Научились запускать Python и исследовать imports.
2. Изучили pip, wheel и sdist со стороны потребителя.
3. Разобрали venv.
4. Изучили resolution и фиксацию зависимостей.
5. Создали проект с pyproject.toml и выполнили pip install .

Теперь рассмотрим тот же процесс со стороны автора пакета.

```mermaid
flowchart TD
    A["Исходное дерево проекта"] --> B["Build frontend"]
    B --> C["Build backend"]
    C --> S["sdist"]
    S --> W["wheel"]
    W --> I["Установка в venv"]
    S --> P["Публикация"]
    W --> P
    P --> R["Индекс дистрибутивов"]
    R --> Q["pip пользователя"]
    Q --> I
    I --> E["import / CLI"]
```

Важно различать:

- **Build** — получить дистрибутив из исходников.
- **Install** — установить дистрибутив в конкретную Python-среду.
- **Publish** — передать готовые дистрибутивы в репозиторий.
- **Execute** — запустить установленный код.

Ни одна из этих операций не является автоматически равной другой.

---

## 2. Сущности и инструменты процесса

| Инструмент или объект | Роль |
|---|---|
| `pyproject.toml` | Декларирует систему сборки, метаданные и настройки проекта. |
| `build` | Frontend, создающий source и wheel distributions. |
| `setuptools` | Один из backend сборки. |
| `Hatchling` | Другой backend сборки. |
| `pip` | Frontend установки, разрешитель зависимостей и инициатор сборки при установке исходников. |
| `wheel` | Устанавливаемый формат архива; существует также отдельный проект с именем wheel. |
| `sdist` | Исходный дистрибутив. |
| `twine` | Инструмент проверки описания и передачи готовых архивов в репозиторий. |
| `PyPI` | Публичный индекс проектов и их опубликованных файлов. |
| `TestPyPI` | Отдельный тестовый индекс публикаций. |

В этой главе важно не смешивать имя формата wheel с одноимённым инструментом. Современный setuptools формирует wheel через собственный backend; наличие файла `.whl` не означает, что его обязательно создали командой установленного отдельно проекта wheel.

---

## 3. Build frontend и build backend глубже

В предыдущей главе мы задали:

```toml
[build-system]
requires = ["setuptools>=77.0.3"]
build-backend = "setuptools.build_meta"
```

Frontend — программа, управляющая сборкой.

Backend — реализация, которая знает:

- Как прочитать метаданные проекта.
- Как обнаружить Python-пакеты.
- Какие файлы включить в исходный архив.
- Какие файлы попадут в wheel.
- Как сформировать Core Metadata и entry points.
- Как обработать бинарные расширения, если они есть и поддерживаются данным backend.

PEP 517 определяет интерфейс между ними.

Ключевые hooks:

```python
build_sdist(sdist_directory, config_settings=None)

build_wheel(
    wheel_directory,
    config_settings=None,
    metadata_directory=None,
)
```

Другие hooks сообщают дополнительные требования к сборке и позволяют заранее подготовить метаданные.

Для editable installations PEP 660 определяет специальные hooks, включая `build_editable`.

### Модель вызова

```mermaid
flowchart TD
    A["python -m build"] --> B["Прочитать build-system"]
    B --> C["Создать изолированную среду сборки"]
    C --> D["Установить build requirements"]
    D --> E["Загрузить backend"]
    E --> F["Вызвать backend hooks"]
    F --> G["Получить путь готового архива"]
    G --> H["Проверки и очистка временной среды"]
```

Frontend и backend — не одна программа. `python -m build` управляет последовательностью действий, а конкретные операции по формированию архивов выполняет выбранный backend.

### Изоляция сборки

Не путай:

- Venv приложения: где проект будет исполняться.
- Временное окружение сборки: где выполняется backend и его зависимости.
- Venv инструментов: где мы установим build и twine.

```mermaid
flowchart TD
    T["Инструментальный .venv-tools"] --> B["build frontend"]
    B --> X["Временное build environment"]
    X --> S["setuptools / hatchling"]
    S --> A["Артефакты dist"]
    A --> V["Целевое .venv приложения"]
    V --> I["Установленный проект и его runtime dependencies"]
```

По умолчанию frontend строит отдельную сборочную среду с нужными build requirements. Это не делает сборку защитной песочницей: backend выполняет код и пользуется доступными процессу правами.

---

## 4. Подготовка лаборатории: расширяем проект из главы 05

Исходный проект:

```text
05-pyproject/
├── pyproject.toml
├── README.md
├── src/domain_tool/
│   ├── __init__.py
│   └── cli.py
└── tests/test_domain.py
```

Если файл или директория отсутствуют, восстанови проект по [[05_Pyproject_TOML|главе 05]].

На новом этапе не изменяем предыдущую учебную директорию.

```bash
mkdir -p ~/python-engineering/06-build/project
cd ~/python-engineering/06-build

PREV="$HOME/python-engineering/05-pyproject"

mkdir -p project/src/domain_tool/data
mkdir -p project/tests project/docs

cp "$PREV/pyproject.toml" "$PREV/README.md" project/
cp "$PREV/src/domain_tool/__init__.py" project/src/domain_tool/
cp "$PREV/src/domain_tool/cli.py" project/src/domain_tool/
cp "$PREV/tests/test_domain.py" project/tests/
```

В `project/pyproject.toml` измени версию:

```toml
version = "0.2.0"
```

Это отдельная учебная версия с новым ресурсом.

### Добавляем ресурс в пакет

Создай `project/src/domain_tool/data/defaults.json`:

```json
{"format": "ascii", "label": "original"}
```

Создай `project/src/domain_tool/resources.py`:

```python
from importlib.resources import files
import json


def defaults() -> dict:
    data = files("domain_tool").joinpath(
        "data",
        "defaults.json",
    )
    return json.loads(data.read_text(encoding="utf-8"))
```

Здесь мы не используем путь относительно текущей рабочей директории, например `open("data/defaults.json")`.

`importlib.resources` обращается к ресурсам относительно импортируемого пакета, что подходит для установленного проекта.

В конец `project/pyproject.toml` добавь:

```toml
[tool.setuptools.package-data]
domain_tool = ["data/*.json"]
```

Это backend-specific настройка отбора package data в setuptools.

### Добавляем документ для исходного дистрибутива

Создай `project/docs/usage.md`:

```markdown
# Usage

Run domain-encode with a domain name.
```

Создай `project/MANIFEST.in`:

```text
include docs/usage.md
```

`MANIFEST.in` — средство setuptools для настройки отбора файлов исходного дистрибутива.

Получаем:

```text
06-build/
└── project/
    ├── pyproject.toml
    ├── README.md
    ├── MANIFEST.in
    ├── docs/
    │   └── usage.md
    ├── src/
    │   └── domain_tool/
    │       ├── __init__.py
    │       ├── cli.py
    │       ├── resources.py
    │       └── data/defaults.json
    └── tests/
        └── test_domain.py
```

Мы намеренно добавили два разных типа файлов:

- JSON-ресурс, нужный установленному приложению.
- Документ исходного проекта, не нужный для исполнения установленного пакета.

При исследовании архивов проверим их фактическое присутствие.

---

## 5. Установка сборочного инструментария

Находясь в корне `~/python-engineering/06-build`:

```bash
python3 -m venv .venv-tools

.venv-tools/bin/python -m pip install \
  "build==1.6.1" \
  "twine==7.0.0"
```

Проверка:

```bash
.venv-tools/bin/python -m build --version
.venv-tools/bin/python -m twine --version
```

Версии закреплены для лаборатории, поскольку именно эта комбинация инструментов проверена. Транзитивные зависимости самих инструментов здесь разрешаются pip; для полной воспроизводимости инструментария их также потребуется фиксировать.

Почему отдельное окружение?

- build и twine не являются runtime-зависимостями domain_tool.
- Они не должны автоматически попадать в зависимости выпускаемого проекта.
- Можно управлять версиями инструментария отдельно от приложения.

---

## 6. Главный эксперимент: python -m build

Запуск из корня лаборатории:

```bash
.venv-tools/bin/python -m build project
```

По умолчанию build создаёт два артефакта:

1. sdist из исходного проекта.
2. wheel, собранный из извлечённого sdist.

Проверенный сокращённый вывод:

```text
* Creating isolated environment: venv+pip...
* Installing packages in isolated environment:
  - setuptools>=77.0.3
* Getting build dependencies for sdist...
* Building sdist...
* Building wheel from sdist
* Creating isolated environment: venv+pip...
* Installing packages in isolated environment:
  - setuptools>=77.0.3
* Building wheel...
Successfully built course_domain_tool-0.2.0.tar.gz
and course_domain_tool-0.2.0-py3-none-any.whl
```

Точное оформление лога зависит от версии build и backend.

Посмотри результат:

```bash
ls -lh project/dist
```

```text
course_domain_tool-0.2.0.tar.gz
course_domain_tool-0.2.0-py3-none-any.whl
```

`dist/` — директория готовых дистрибутивов. Она отличается от временных промежуточных директорий сборки.

### Почему сначала sdist, затем wheel

```mermaid
flowchart TD
    A["Полное исходное дерево"] --> B["build_sdist"]
    B --> C["sdist.tar.gz"]
    C --> D["Извлечь файлы sdist"]
    D --> E["build_wheel"]
    E --> F["wheel"]
```

Такой порядок проверяет важное свойство исходного архива: способен ли он служить источником для сборки wheel без опоры на файлы, оставшиеся только в оригинальной директории.

Это проверка достаточности исходного набора файлов для аналогичной сборки, а не доказательство прохождения всех тестов приложения.

### Другие режимы

Только sdist из исходного дерева:

```bash
.venv-tools/bin/python -m build --sdist project
```

Только wheel из исходного дерева:

```bash
.venv-tools/bin/python -m build --wheel project
```

С явным выходным каталогом, чтобы не перезаписывать нужные для эксперимента файлы:

```bash
.venv-tools/bin/python -m build --wheel --outdir direct-wheel project
```

`--sdist --wheel` строит оба дистрибутива непосредственно из исходного дерева, в отличие от стандартной последовательности без этих флагов.

В build 1.6.1 также поддерживается передача готового source-архива как входа для сборки wheel:

```bash
.venv-tools/bin/python -m build \
  --outdir rebuilt-wheel \
  project/dist/course_domain_tool-0.2.0.tar.gz
```

Операции создают архивы, а не устанавливают domain_tool в venv приложения.

---

## 7. Что такое sdist на физическом уровне

```bash
file project/dist/course_domain_tool-0.2.0.tar.gz
tar -tzf project/dist/course_domain_tool-0.2.0.tar.gz
```

Реальный sdist содержит следующее дерево (служебные части сокращены):

```text
course_domain_tool-0.2.0/
├── PKG-INFO
├── pyproject.toml
├── README.md
├── MANIFEST.in
├── setup.cfg
├── docs/
│   └── usage.md
├── src/
│   ├── course_domain_tool.egg-info/
│   └── domain_tool/
│       ├── __init__.py
│       ├── cli.py
│       ├── resources.py
│       └── data/defaults.json
└── tests/
    └── test_domain.py
```

sdist — архив исходного проекта, содержащий файлы, необходимые для сборки соответствующего дистрибутива.

В стандартном современном sdist:

- Архив использует формат `.tar.gz`.
- Файлы находятся под общей корневой директорией.
- В корне присутствуют pyproject.toml и PKG-INFO согласно спецификации формата.
- PKG-INFO содержит Core Metadata.

### PKG-INFO

```bash
tar -xOzf project/dist/course_domain_tool-0.2.0.tar.gz \
  course_domain_tool-0.2.0/PKG-INFO
```

Проверь:

- Name.
- Version.
- Summary.
- Requires-Python.
- Requires-Dist.
- Provides-Extra.

Метаданные сформированы backend на основе деклараций исходного проекта.

### Служебные файлы setuptools

В нашей конкретной сборке setuptools появились:

- `src/course_domain_tool.egg-info/`.
- `SOURCES.txt`.
- `PKG-INFO` внутри egg-info.
- Сгенерированный setup.cfg внутри sdist.

Это артефакты работы backend. Они не означают, что мы обязаны вручную добавить setup.py или setup.cfg в исходный проект с pyproject.toml.

`SOURCES.txt` позволяет изучить перечень исходных файлов, который сформировал setuptools.

---

## 8. Что такое wheel на физическом уровне

```bash
file project/dist/course_domain_tool-0.2.0-py3-none-any.whl

.venv-tools/bin/python -m zipfile -l \
  project/dist/course_domain_tool-0.2.0-py3-none-any.whl
```

Реально созданный setuptools wheel:

```text
domain_tool/
├── __init__.py
├── cli.py
├── resources.py
└── data/
    └── defaults.json

course_domain_tool-0.2.0.dist-info/
├── METADATA
├── WHEEL
├── entry_points.txt
├── top_level.txt
└── RECORD
```

Это ZIP-архив стандартизированной структуры. В нашем wheel нет:

- Исходной внешней директории src.
- Тестов.
- Отдельной docs/usage.md.
- Оригинального pyproject.toml.
- MANIFEST.in.

Эти файлы отсутствуют именно в проверенном wheel. Другие проекты и backend могут включать дополнительные ресурсы согласно своей конфигурации.

### Почему src исчез

```text
Исходник:
src/domain_tool/__init__.py

Wheel:
domain_tool/__init__.py

После установки:
site-packages/domain_tool/__init__.py
```

Backend преобразовал структуру исходного дерева в структуру устанавливаемого дистрибутива.

Директория src была частью организации исходного проекта, а не частью имени импортируемого namespace.

---

## 9. Метаданные wheel и физическая проверка содержимого

### WHEEL и METADATA

```bash
.venv-tools/bin/python - <<'PY'
from zipfile import ZipFile

path = "project/dist/course_domain_tool-0.2.0-py3-none-any.whl"
info = "course_domain_tool-0.2.0.dist-info/"

with ZipFile(path) as z:
    print("WHEEL:")
    print(z.read(info + "WHEEL").decode())

    print("METADATA:")
    print(z.read(info + "METADATA").decode())

    print("ENTRY POINTS:")
    print(z.read(info + "entry_points.txt").decode())
PY
```

Реальный WHEEL:

```text
Wheel-Version: 1.0
Generator: setuptools (84.2.1)
Root-Is-Purelib: true
Tag: py3-none-any
```

Расшифровка:

- Wheel-Version — версия формата самого wheel.
- Generator — инструмент, создавший архив.
- Root-Is-Purelib — тип размещения файлов из корня архива.
- Tag — совместимость wheel.

`Wheel-Version: 1.0` не является версией нашего проекта.

### Entry points

```text
[console_scripts]
domain-encode = domain_tool.cli:main
```

Эти записи используются установщиком при создании команд.

### RECORD: контроль целостности файлов

Из главы 02 уже знаем, что RECORD описывает файлы, их хеши и размеры.

Проверим все записанные элементы нашего архива:

```bash
.venv-tools/bin/python - <<'PY'
import base64
import csv
import hashlib
import io
from zipfile import ZipFile

path = "project/dist/course_domain_tool-0.2.0-py3-none-any.whl"
record = "course_domain_tool-0.2.0.dist-info/RECORD"

with ZipFile(path) as z:
    rows = csv.reader(io.StringIO(z.read(record).decode()))

    for filename, digest, size in rows:
        if not digest:
            continue

        algorithm, expected = digest.split("=", 1)
        raw = z.read(filename)

        actual = base64.urlsafe_b64encode(
            hashlib.new(algorithm, raw).digest()
        ).decode().rstrip("=")

        assert expected == actual, filename
        assert int(size) == len(raw), filename

    print("all recorded hashes and sizes valid")
PY
```

Проверенный вывод:

```text
all recorded hashes and sizes valid
```

Это проверка согласованности записанных файлов с RECORD, а не самостоятельная оценка безопасности или происхождения кода.

### SHA-256 целого архива

```bash
sha256sum project/dist/*
```

Хеш файла wheel целиком отличается по назначению от хеша отдельного файла внутри RECORD.

- RECORD описывает содержимое каждого записанного файла.
- Хеш архива позволяет идентифицировать конкретный артефакт целиком.
- Lock-файлы и hash-checking установки работают с проверкой целевого артефакта по допустимому хешу.

---

## 10. Package data и MANIFEST.in: два разных вопроса

Сравним содержимое:

```bash
tar -tzf project/dist/course_domain_tool-0.2.0.tar.gz | grep -E 'defaults.json|usage.md|test_domain.py'

.venv-tools/bin/python - <<'PY'
from zipfile import ZipFile

with ZipFile("project/dist/course_domain_tool-0.2.0-py3-none-any.whl") as z:
    for name in z.namelist():
        if name.endswith(("defaults.json", "usage.md", "test_domain.py")):
            print(name)
PY
```

Результат:

| Файл | sdist | wheel |
|---|---|---|
| domain_tool/data/defaults.json | Есть | Есть |
| docs/usage.md | Есть | Нет |
| tests/test_domain.py | Есть | Нет |
| pyproject.toml | Есть | Нет |
| domain_tool/cli.py | Есть | Есть |

Это фактический результат нашей сборки setuptools, а не универсальное правило для всех backend.

Почему?

```toml
[tool.setuptools.package-data]
domain_tool = ["data/*.json"]
```

задаёт package data, которое должно попасть в пакет.

```text
# MANIFEST.in
include docs/usage.md
```

управляет включением отдельного файла в исходный дистрибутив.

Наличие файла в sdist само по себе не гарантирует его включение в wheel. Вместе с тем правила setuptools по включению package data и manifest взаимодействуют, поэтому не нужно считать эти механизмы полностью независимыми при сложной конфигурации.

### Типичная ошибка

Из исходного дерева код работает:

```python
open("src/domain_tool/data/defaults.json")
```

После установки ресурс находится в другом физическом месте.

Поэтому в нашем пакете:

```python
from importlib.resources import files

files("domain_tool").joinpath("data", "defaults.json")
```

Этот подход привязывает доступ к импортируемому пакету, а не к исходному дереву разработчика.

---

## 11. Wheel-теги и машинный код

Наш артефакт:

```text
course_domain_tool-0.2.0-py3-none-any.whl
```

| Часть | Значение |
|---|---|
| course_domain_tool | Нормализованное имя дистрибутива |
| 0.2.0 | Версия проекта |
| py3 | Python tag |
| none | ABI tag |
| any | Platform tag |

В данном архиве только Python-код, JSON-ресурс и метаданные.

Wheel не обязан содержать машинный код. Pure-Python wheel — полноценный устанавливаемый дистрибутив.

Другой, иллюстративный вариант:

```text
example-1.0-cp312-cp312-manylinux_2_17_x86_64.whl
```

Такой набор тегов описывает wheel, предназначенный для совместимой конфигурации CPython 3.12 и Linux x86-64 с соответствующим ABI и условиями платформы.

Платформозависимые проекты могут содержать бинарные расширения:

```text
example/_native.cpython-312-x86_64-linux-gnu.so
```

В CPython это extension-модуль, который импортёр загружает через механизм расширений, а не исполняет как исходный .py.

Чтобы создать wheel с таким компонентом, backend должен выполнить необходимые шаги компиляции и упаковки. Для разных Python, ABI и платформ могут требоваться отдельные wheel.

Проверить теги своей среды:

```bash
.venv-tools/bin/python -m pip debug --verbose
```

Даже `py3-none-any` не означает совместимость с каждой версией Python независимо от Requires-Python. В нашем проекте отдельно задекларировано:

```toml
requires-python = ">=3.11"
```

Native extension не входит в практическую сборку этой главы: текущая лаборатория посвящена стандартному pure-Python проекту.

---

## 12. Проверка установки wheel без дерева исходников

Подготовим локальный каталог зависимостей:

```bash
mkdir -p wheelhouse

.venv-tools/bin/python -m pip download \
  --no-deps \
  --only-binary=:all: \
  --dest wheelhouse \
  idna==3.10 setuptools==84.2.1
```

- idna нужен приложению.
- setuptools будет нужен позже для эксперимента с установкой из sdist и editable mode.
- Установка готового wheel нашего проекта не требует backend setuptools.

Создаём отдельное окружение потребителя:

```bash
python3 -m venv .venv-wheel
```

Устанавливаем:

```bash
.venv-wheel/bin/python -m pip install \
  --no-index \
  --find-links=wheelhouse \
  project/dist/course_domain_tool-0.2.0-py3-none-any.whl
```

Проверенный результат:

```text
Successfully installed course-domain-tool-0.2.0 idna-3.10
```

Ключевое наблюдение: в этом сценарии отсутствовала стадия сборки собственного проекта.

pip получил готовый wheel, разрешил runtime requirements и установил архивы.

### Проверка импортов и ресурсов

```bash
.venv-wheel/bin/python - <<'PY'
import domain_tool
from importlib.metadata import version
from domain_tool.resources import defaults

print("module:", domain_tool.__file__)
print("version:", version("course-domain-tool"))
print("resource:", defaults())
print("result:", domain_tool.encode_domain("пример.рф"))
PY
```

Проверенный вывод:

```text
module: /.../.venv-wheel/lib/python3.12/site-packages/domain_tool/__init__.py
version: 0.2.0
resource: {'format': 'ascii', 'label': 'original'}
result: xn--e1afmkfd.xn--p1ai
```

Путь содержит site-packages нового окружения, а не project/src.

Для дополнительной проверки уйди из рабочей директории:

```bash
ROOT="$PWD"
cd /tmp

"$ROOT/.venv-wheel/bin/domain-encode" пример.рф
"$ROOT/.venv-wheel/bin/python" -c 'from domain_tool.resources import defaults; print(defaults())'

cd "$ROOT"
```

Проверка выполнена вне исходной директории, поэтому работа не зависит от случайного доступа к файлам через текущую директорию.

```bash
.venv-wheel/bin/python -m pip check
.venv-wheel/bin/python -m pip list
```

```text
No broken requirements found.
```

---

## 13. Что физически произошло после установки wheel

Изучи установленное состояние:

```bash
.venv-wheel/bin/python -m pip show -f course-domain-tool

.venv-wheel/bin/python - <<'PY'
from importlib import metadata

dist = metadata.distribution("course-domain-tool")

print(dist.read_text("INSTALLER"))
print(dist.read_text("direct_url.json"))
print(dist.read_text("entry_points.txt"))
PY
```

В нашем Linux-окружении:

- Код пакета размещён в .venv-wheel/lib/python3.12/site-packages/domain_tool.
- Метаданные размещены в course_domain_tool-0.2.0.dist-info.
- В .venv-wheel/bin создана CLI-команда.
- pip записал INSTALLER.
- Для установки из локального файла добавлен direct_url.json, содержащий file URL и хеш исходного архива.
- RECORD установленного проекта учитывает изменения состава файлов после установки.

Сокращённая модель:

```mermaid
flowchart TD
    A["wheel ZIP"] --> B["Код и package data"]
    A --> C[".dist-info"]
    A --> D["entry_points.txt"]
    B --> E["site-packages/domain_tool"]
    C --> F["site-packages/*.dist-info"]
    D --> G[".venv/bin/domain-encode"]
    F --> H["pip и importlib.metadata"]
    E --> I["import domain_tool"]
```

Установщик работает с несколькими адресами назначения. Wheel — не просто архив, который всегда достаточно вручную распаковать в одну папку: возможны перенос данных согласно installation scheme, генерация CLI, обновление метаданных и другие операции.

---

## 14. Entry points и CLI-launcher

Прочитай файл команды, созданный pip:

```bash
head -n 20 .venv-wheel/bin/domain-encode
```

В проверенном окружении:

```python
#!/.../.venv-wheel/bin/python
import sys
from domain_tool.cli import main
if __name__ == '__main__':
    sys.argv[0] = sys.argv[0].removesuffix('.exe')
    sys.exit(main())
```

Путь shebang и точный шаблон launcher зависят от платформы и установщика. Этот пример — сокращённый вывод нашего теста на Linux.

Почему вызов команды запускает нужный Python:

1. Shell выбирает исполняемый файл команды.
2. Shebang определяет интерпретатор.
3. Скрипт импортирует callable, указанный в entry point.
4. Вызывает main().
5. Результат передаётся sys.exit() как код завершения или другой поддерживаемый результат.

Проверяем:

```bash
.venv-wheel/bin/domain-encode пример.рф
echo $?
```

```text
xn--e1afmkfd.xn--p1ai
0
```

### Метаданные обнаружения entry points

```bash
.venv-wheel/bin/python - <<'PY'
from importlib.metadata import entry_points

for ep in entry_points(group="console_scripts"):
    if ep.name == "domain-encode":
        print(ep.name, ep.value)
PY
```

Ожидаемый результат:

```text
domain-encode domain_tool.cli:main
```

Эти сведения можно прочитать без запуска CLI. Загрузка callable через API entry points и его выполнение — отдельные операции.

---

## 15. Установка из sdist: что отличается от wheel

Создаём второе чистое окружение:

```bash
python3 -m venv .venv-sdist
```

Устанавливаем **исходный архив**:

```bash
.venv-sdist/bin/python -m pip install \
  --no-index \
  --find-links=wheelhouse \
  project/dist/course_domain_tool-0.2.0.tar.gz
```

Проверенный сокращённый вывод:

```text
Processing ./project/dist/course_domain_tool-0.2.0.tar.gz
Installing build dependencies: started
Getting requirements to build wheel: started
Preparing metadata (pyproject.toml): started
Building wheel for course-domain-tool (pyproject.toml): started
Created wheel for course-domain-tool: filename=course_domain_tool-0.2.0-py3-none-any.whl
Successfully installed course-domain-tool-0.2.0 idna-3.10
```

Поскольку wheelhouse содержит setuptools, изолированный build-процесс выполнился локально без обращения к индексу.

### Сравнение двух установок

```mermaid
flowchart TD
    W["Готовый wheel"] --> I1["Установка готового дистрибутива"]
    S["sdist.tar.gz"] --> B["Извлечь исходники"]
    B --> R["Подготовить build requirements"]
    R --> C["Вызвать backend"]
    C --> W2["Собранный wheel"]
    W2 --> I2["Установка дистрибутива"]
    I1 --> E1[".venv-wheel"]
    I2 --> E2[".venv-sdist"]
```

Проверяем:

```bash
.venv-sdist/bin/domain-encode пример.рф

.venv-sdist/bin/python - <<'PY'
from domain_tool.resources import defaults
from importlib.metadata import version

print(version("course-domain-tool"))
print(defaults())
PY

.venv-sdist/bin/python -m pip check
```

Проверено:

```text
xn--e1afmkfd.xn--p1ai
0.2.0
{'format': 'ascii', 'label': 'original'}
No broken requirements found.
```

На выходе в обоих окружениях установлен один и тот же логический проект версии 0.2.0. Однако отдельно созданные wheel-файлы не обязаны быть побитово идентичны: их байтовое содержимое зависит от сборочной среды и метаданных артефакта.

### Что может сломать установку из sdist

- Недостающий исходный файл.
- Недоступные build dependencies.
- Несовместимая версия интерпретатора.
- Отсутствие компилятора или системных заголовков для native extension.
- Ошибка backend.

Готовый совместимый wheel позволяет исключить этап локальной сборки проекта у потребителя.

---

## 16. pip wheel — ещё один способ собрать wheel

```bash
.venv-tools/bin/python -m pip wheel \
  --no-index \
  --find-links=wheelhouse \
  --no-deps \
  --wheel-dir wheel-only \
  ./project
```

Проверенный результат:

```text
Successfully built course-domain-tool
```

Артефакт:

```text
wheel-only/course_domain_tool-0.2.0-py3-none-any.whl
```

Мы использовали pip как frontend сборки wheel.

Отличие от build:

| Команда | Назначение |
|---|---|
| `python -m build` | Стандартный workflow формирования sdist и wheel проекта |
| `python -m build --wheel` | Сформировать только wheel |
| `python -m pip wheel .` | Получить wheel для требования, включая зависимости при разрешённых настройках |
| `python -m pip install .` | Собрать при необходимости и установить проект |
| `python -m pip download ...` | Получить дистрибутивы для выбранных требований |

Мы указали `--no-deps`, поэтому wheel-only содержит артефакт собственного проекта, а не все его runtime-зависимости.

---

## 17. Editable installation: работа над проектом без постоянной пересборки

До сих пор обычная установка копировала содержимое wheel в site-packages.

Это значит, что изменение project/src/domain_tool после установки не изменяет автоматически уже установленную копию.

Чтобы удобно разрабатывать пакет, применяется editable installation.

### Эксперимент 3 — создать отдельное editable-окружение

```bash
python3 -m venv .venv-edit

.venv-edit/bin/python -m pip install \
  --no-index \
  --find-links=wheelhouse \
  -e project
```

Проверенный лог содержал:

```text
Obtaining file:///.../project
Checking if build backend supports build_editable
Getting requirements to build editable
Preparing editable metadata (pyproject.toml)
Building editable for course-domain-tool
Successfully installed course-domain-tool-0.2.0 idna-3.10
```

В PEP 660 editable installation использует специальный протокол backend. В нашей реализации сформирован промежуточный editable wheel, предназначенный для взаимодействия backend и frontend, а не для передачи другим пользователям или публикации.

### Проверяем реальные пути

```bash
.venv-edit/bin/python -c 'import domain_tool; print(domain_tool.__file__)'

.venv-wheel/bin/python -c 'import domain_tool; print(domain_tool.__file__)'
```

Проверено:

```text
/.../06-build/project/src/domain_tool/__init__.py
/.../06-build/.venv-wheel/lib/python3.12/site-packages/domain_tool/__init__.py
```

Обычная установка использует установленную копию. Editable — исходное дерево.

### Как это реализовано в проверенном setuptools

```bash
find .venv-edit/lib -name '__editable__*.pth' -type f -print
```

Проверенный файл:

```text
.venv-edit/lib/python3.12/site-packages/__editable__.course_domain_tool-0.2.0.pth
```

Его содержимое:

```text
/.../06-build/project/src
```

Стандартная обработка site и .pth делает src доступной для импорта.

Для других конфигураций setuptools или других backend применяются иные механизмы: import finder, ссылки, специальное дерево и т. д. Главное свойство editable определяется не наличием конкретного .pth-файла, а возможностью использовать исходный проект как установленный.

### direct_url.json

```bash
.venv-edit/bin/python - <<'PY'
from importlib.metadata import distribution

print(distribution("course-domain-tool").read_text("direct_url.json"))
PY
```

В проверенном окружении:

```json
{
  "dir_info": {
    "editable": true
  },
  "url": "file:///.../06-build/project"
}
```

### Эксперимент 4 — меняем исходный ресурс

Измени только файл ресурса в лабораторном исходном проекте:

```bash
printf '{"format": "ascii", "label": "changed"}\n' \
  > project/src/domain_tool/data/defaults.json
```

Запусти оба окружения новыми процессами:

```bash
.venv-edit/bin/python -c 'from domain_tool.resources import defaults; print(defaults())'

.venv-wheel/bin/python -c 'from domain_tool.resources import defaults; print(defaults())'
```

Проверенный результат:

```text
{'format': 'ascii', 'label': 'changed'}
{'format': 'ascii', 'label': 'original'}
```

Объяснение:

- Editable читает ресурс из исходного дерева.
- Обычная установка читает ресурс из установленной копии.
- Уже созданный wheel не изменился от редактирования исходника.

Восстанови исходное содержимое, чтобы не нарушить дальнейшие эксперименты:

```bash
printf '{"format": "ascii", "label": "original"}\n' \
  > project/src/domain_tool/data/defaults.json
```

### Границы editable

Изменение Python-кода в уже доступном исходном пакете становится видимым при новом импорте в новом процессе.

Но изменение следующих данных может потребовать нового шага установки или сборки:

- Версии и других метаданных.
- Декларации зависимостей.
- Entry points.
- Правил обнаружения модулей.
- Компилируемых расширений.

Кеш sys.modules в уже работающем процессе тоже никуда не исчезает из-за editable mode.

> [!important]
> Editable installation — способ разработки. Перед выпуском нужно проверять обычную установку настоящего wheel из dist, поскольку именно такой артефакт получат потребители.

---

## 18. Сборка того же проекта с Hatchling

Мы доказали, что frontend создаёт дистрибутив через backend setuptools.

Теперь заменим backend и сравним результаты, не меняя публичные метаданные и исходный код.

### Создаём отдельную копию

В корне лаборатории:

```bash
mkdir -p hatch-project/src

cp project/README.md project/pyproject.toml hatch-project/
cp -r project/src/domain_tool hatch-project/src/
cp -r project/tests project/docs hatch-project/
```

Окружения, dist и служебные egg-info из исходного setuptools-проекта не копируем.

В hatch-project/pyproject.toml замени:

```toml
[build-system]
requires = ["setuptools>=77.0.3"]
build-backend = "setuptools.build_meta"
```

на:

```toml
[build-system]
requires = ["hatchling>=1.27"]
build-backend = "hatchling.build"
```

Удали обе секции:

```toml
[tool.setuptools.packages.find]
where = ["src"]

[tool.setuptools.package-data]
domain_tool = ["data/*.json"]
```

Добавь:

```toml
[tool.hatch.build.targets.wheel]
packages = ["src/domain_tool"]

[tool.hatch.build.targets.sdist]
include = ["src", "tests", "docs", "README.md", "pyproject.toml"]
```

Остальные стандартные метаданные и настройки pytest/Ruff оставь без изменения.

Это явный отбор файлов для данного примера:

- Wheel включает выбранный импортируемый пакет и его ресурсы.
- sdist включает исходники, тесты, документы, README и конфигурацию.

Hatchling не использует setuptools-specific MANIFEST.in как часть его собственной конфигурации.

### Запускаем прежний frontend

```bash
.venv-tools/bin/python -m build hatch-project
```

Проверенный ход:

```text
* Installing packages in isolated environment:
  - hatchling>=1.27
* Building sdist...
* Building wheel from sdist
* Building wheel...
Successfully built course_domain_tool-0.2.0.tar.gz
and course_domain_tool-0.2.0-py3-none-any.whl
```

Проверяем архив:

```bash
.venv-tools/bin/python - <<'PY'
from zipfile import ZipFile

with ZipFile(
    "hatch-project/dist/course_domain_tool-0.2.0-py3-none-any.whl"
) as z:
    print(*z.namelist(), sep="\n")
    print(z.read("course_domain_tool-0.2.0.dist-info/WHEEL").decode())
PY
```

В проверенной сборке:

```text
domain_tool/__init__.py
domain_tool/cli.py
domain_tool/resources.py
domain_tool/data/defaults.json
course_domain_tool-0.2.0.dist-info/METADATA
course_domain_tool-0.2.0.dist-info/WHEEL
course_domain_tool-0.2.0.dist-info/entry_points.txt
course_domain_tool-0.2.0.dist-info/RECORD

Wheel-Version: 1.0
Generator: hatchling 1.33.0
Root-Is-Purelib: true
Tag: py3-none-any
```

Схема wheel согласуется с общим стандартом Python packaging. Backend-specific файлы могут отличаться.

| Setuptools | Hatchling |
|---|---|
| setuptools.build_meta | hatchling.build |
| tool.setuptools.* | tool.hatch.build.* |
| MANIFEST.in и настройки package data | Настройки отбора файлов Hatchling |
| Стандартные project metadata | Те же стандартные project metadata |
| Выход wheel/sdist | Выход wheel/sdist |

Мы сравнили два способа сборки одной учебной версии. Их выходные архивы имеют одинаковые имена, но разные источники и содержимое метаданных. **Не публикуй оба комплекта как одну и ту же версию одного проекта.** Храни артефакты по разным локальным директориям, как в лаборатории.

---

## 19. Twine: локальная проверка дистрибутивов

До публикации можно проверить архивы:

```bash
.venv-tools/bin/python -m twine check --strict project/dist/*
.venv-tools/bin/python -m twine check --strict hatch-project/dist/*
```

Фактический результат для обоих backend:

```text
Checking ...course_domain_tool-0.2.0-py3-none-any.whl: PASSED
Checking ...course_domain_tool-0.2.0.tar.gz: PASSED
```

Различие:

- `twine check` — локальная проверка дистрибутивов, прежде всего корректности long description для представления в PyPI.
- `--strict` превращает предупреждения в ошибки.
- `twine upload` — отдельная команда отправки файлов в репозиторий.

Успешная проверка twine не означает:

- Что тесты приложения прошли.
- Что все нужные файлы включены.
- Что код безопасен.
- Что имя проекта доступно.
- Что сборка одобрена к публикации.
- Что пакет гарантированно совместим со всеми платформами.

Поэтому в этой лаборатории независимо выполнены:

- Проверка структуры archive.
- Проверка RECORD.
- Установка wheel.
- Установка sdist.
- Проверка импорта и CLI.
- Проверка ресурсов.
- pip check.
- twine check.

### Рекомендуемый контроль перед релизом

1. Построить оба артефакта из проверенного исходного дерева.
2. Проверить содержимое sdist и wheel.
3. Проверить метаданные и описание.
4. Установить wheel в чистое окружение.
5. Отдельно установить из sdist.
6. Запустить тесты и smoke checks.
7. Сохранить хеши артефактов.
8. Проверить выбранные файлы, версию и репозиторий перед фактической публикацией.

---

## 20. PyPI: проект, релиз и файл

На стороне индекса несколько уровней.

```mermaid
flowchart TD
    P["Project: my-package"] --> R1["Release 0.1.0"]
    P --> R2["Release 0.2.0"]
    R2 --> S["sdist"]
    R2 --> W1["wheel Linux"]
    R2 --> W2["wheel Windows"]
    R2 --> W3["wheel macOS"]
```

- Project — именованная сущность в индексе.
- Release — версия выпуска.
- Distribution file — отдельный опубликованный архив.

Для pure-Python проекта, как наш локальный пример, одна версия может иметь sdist и платформонезависимый wheel.

Публикация обычно передаёт в репозиторий уже готовые архивы. PyPI не обязан собирать wheel из переданного исходного проекта.

После успешной публикации pip пользователя получает сведения о доступных файлах через интерфейсы индекса, выбирает кандидат и выполняет установку.

Это завершает цепочку, которую исследовали в главе 02:

```mermaid
flowchart LR
    A["Автор: исходники"] --> B["Сборка"]
    B --> C["Публикация архивов"]
    C --> D["Индекс"]
    D --> E["pip пользователя"]
    E --> F["site-packages"]
    F --> G["import"]
```

### Неизменяемость опубликованного имени файла

PyPI не разрешает повторное использование ранее опубликованного имени distribution file даже после удаления соответствующего файла.

Поэтому при исправлении опубликованного артефакта обычно нужно:

- Изменить версию.
- Пересобрать проект.
- Повторить проверки.
- Выпустить новый артефакт.

Не пытайся исправить установленную пользователями версию незаметной заменой файла того же релиза.

---

## 21. TestPyPI и настоящая публикация — отдельный шаг

TestPyPI используется для проверки процесса публикации в отдельном индексе.

**В этой главе ничего не загружаем.** Команды ниже описывают порядок для собственного подготовленного проекта с проверенным уникальным именем и разрешением на публикацию.

Учебный course-domain-tool публиковать не нужно.

### Подготовка

Для своего будущего публикуемого проекта:

1. Выбрать и проверить доступность уникального имени.
2. Подготовить реальное описание и корректные сведения об авторстве.
3. Определить применимую лицензию и включить необходимые файлы.
4. Убедиться, что в sdist и wheel отсутствуют случайные секреты, внутренние документы и другие приватные данные.
5. Создать отдельный аккаунт TestPyPI при необходимости.
6. Настроить поддерживаемый способ аутентификации, например API token.

Проверки выполняются до передачи архива стороннему сервису.

### Отправка на TestPyPI

Для собственных готовых файлов из нужной директории dist:

```bash
python -m twine check --strict dist/*
```

Только после осознанной проверки файлов и назначения:

```bash
python -m twine upload --repository testpypi dist/*
```

При token-аутентификации используется имя пользователя `__token__` и API token вместо пароля согласно инструкции сервиса.

Не записывай токены в исходный код, pyproject.toml, Git и команды, которые сохраняются в истории shell. Вводи их через предназначенный защищённый механизм, например интерактивный запрос Twine или настройку секретов CI.

### Проверка загрузки из TestPyPI

TestPyPI — отдельный индекс. Поэтому не следует автоматически скачивать все зависимости проекта с него.

Для собственного опубликованного wheel после установки необходимых runtime dependencies из доверенного источника:

```bash
python -m pip install \
  --index-url https://test.pypi.org/simple/ \
  --no-deps \
  --only-binary=:all: \
  "YOUR-UNIQUE-PACKAGE==0.1.0"
```

`YOUR-UNIQUE-PACKAGE` — место для реального имени собственного проекта, не готовая команда для нашей лаборатории.

Почему параметры важны:

- `--index-url` выбирает TestPyPI.
- `--no-deps` не пытается получать runtime-зависимости из тестового индекса.
- `--only-binary=:all:` требует wheel, исключая сборку случайного sdist и получение его build dependencies.

Не объединяй TestPyPI и PyPI через `--extra-index-url` для этой проверки: это создаёт риск выбора нежелательных кандидатов из другого индекса.

### Production PyPI

После завершения проверки, получения прав публикации и выбора реального проекта используется соответствующий production-репозиторий.

```bash
python -m twine upload --repository pypi dist/*
```

Это команда с внешним эффектом. Её нельзя запускать только потому, что локальная сборка прошла.

Для автоматических release workflow PyPI также поддерживает Trusted Publishing, где доверенный CI-workflow получает краткоживущие полномочия. Настройка такого workflow — отдельная задача; не требуется для локального изучения packaging.

---

## 22. Воспроизводимость сборки и воспроизводимость установки

В главе 04 мы зафиксировали установленный набор runtime dependencies.

Но для самой сборки существует другой набор факторов:

- Версия Python.
- Версия backend.
- Build requirements.
- Параметры сборки.
- Содержимое исходного дерева.
- Платформа и архитектура.
- Внешние компиляторы и библиотеки.
- Временные и файловые метаданные артефакта.

Обрати внимание на наш файл:

```toml
[build-system]
requires = ["setuptools>=77.0.3"]
```

Это диапазон, а не точно закреплённый build backend.

Сегодня при сборке использовался setuptools 84.2.1. При следующей сборке resolver build dependencies может выбрать другой совместимый релиз.

Поэтому:

- Одинаковая версия проекта не гарантирует одинаковый SHA-256 wheel после независимой сборки.
- Одинаковые исходники не означают идентичные бинарные артефакты во всех средах.
- `SOURCE_DATE_EPOCH` и другие средства помогают управлять некоторыми метаданными воспроизводимости, если backend и остальные инструменты их поддерживают.
- Для выпуска разумно проверять и сохранять хеши конкретных готовых артефактов, которые действительно будут опубликованы.

В наших проверках wheel из обычного build и wheel, полученный при установке sdist, имели одинаковое имя и версию, но разные SHA-256.

Это наглядно подтверждает различие:

```text
Логически тот же дистрибутив по имени и версии
                         ≠
Тот же файл по байтам
```

### Что сохранять

В Git хранятся:

- Исходный код.
- Конфигурация сборки.
- Декларации и фиксированные требования.
- Тесты.
- Документация.

В каталоге артефактов, системе CI или индексе сохраняются готовые выпуски:

- wheel.
- sdist.
- Хеши и другие сведения о выпуске.

Venv и временные build environments пересоздаются.

---

## 23. Диагностика сборки и установки

### 1. Backend не загружается

Проверь:

```toml
[build-system]
requires = ["setuptools>=77.0.3"]
build-backend = "setuptools.build_meta"
```

Сопоставь указанную зависимость, доступность кандидата, версию Python и имя backend.

### 2. Wheel создан, но исходный пакет не попал внутрь

```bash
.venv-tools/bin/python -m zipfile -l project/dist/course_domain_tool-0.2.0-py3-none-any.whl
```

Проверь package discovery. Для нашего setuptools-проекта:

```toml
[tool.setuptools.packages.find]
where = ["src"]
```

### 3. В исходниках есть ресурс, но после установки он отсутствует

Сравни:

```text
source tree → sdist → wheel → installed files
```

На каком переходе файл исчез?

Для package data проверь настройки backend, а также доступ к ресурсу через importlib.resources.

### 4. Установка sdist работает у автора, но не у пользователя

Проверь:

- Полный состав sdist.
- Доступность build dependencies.
- Поддерживаемые версии Python.
- Компиляторы и системные библиотеки, если это native extension.
- Не ссылается ли сборка на файлы, оставшиеся вне source-архива.

### 5. Editable работает, обычный wheel — нет

Скорее всего, источник различия нужно искать в наборе упакованных файлов и правилах импорта. В editable mode Python получает доступ к исходному дереву; wheel содержит только то, что включил backend.

Поэтому сравни import origin и дерево архива.

### 6. Twine check успешен, но публикация отклонена

Локальная проверка не подтверждает:

- Права публикации проекта.
- Доступность имени.
- Корректность токена.
- Допустимость повторного имени файла.
- Рабочее состояние целевого индекса.

Проверь сообщение репозитория и документацию сервиса. Не повторяй загрузку без понимания причины.

---

## 24. Контрольные задания

### Практическая лаборатория

- [ ] Взять проект предыдущей главы и изменить учебную версию на 0.2.0.
- [ ] Добавить JSON-ресурс, package-data и документ исходного архива.
- [ ] Установить build и twine в отдельный venv.
- [ ] Собрать sdist и wheel стандартным `python -m build`.
- [ ] Объяснить почему wheel по умолчанию строится из sdist.
- [ ] Исследовать sdist через tar.
- [ ] Исследовать wheel через zipfile.
- [ ] Объяснить назначение PKG-INFO, METADATA, WHEEL, RECORD.
- [ ] Проверить все записанные хеши wheel.
- [ ] Сравнить package data, документацию и тесты в двух архивах.
- [ ] Установить wheel в независимое окружение.
- [ ] Прочитать установленный JSON и выполнить CLI.
- [ ] Изучить сгенерированный launcher и entry points.
- [ ] Установить sdist в новое окружение с локальными build requirements.
- [ ] Создать editable installation.
- [ ] Найти editable .pth и direct_url.json при соответствующей реализации.
- [ ] Сравнить поведение после изменения исходного ресурса.
- [ ] Собрать тот же проект через Hatchling в отдельной директории.
- [ ] Проверить оба комплекта артефактов через twine check --strict.
- [ ] Вычислить SHA-256 готовых дистрибутивов.
- [ ] Составить план реального релиза, не публикуя учебный проект.

### Контрольные вопросы

1. В чём различие frontend и backend?
2. Почему build dependencies не обязаны попадать в runtime environment?
3. Какую проверку даёт стандартная последовательность `python -m build`?
4. Что физически находится в sdist?
5. Что физически находится в wheel?
6. Почему директория src не является обязательной частью wheel?
7. Чем PKG-INFO отличается от установленного METADATA?
8. Как package data попадает в архив?
9. Что регулирует MANIFEST.in?
10. Зачем использовать importlib.resources?
11. Что проверяет RECORD?
12. Почему хеш wheel отличается от хеша отдельных файлов?
13. Каким способом создаётся CLI-команда после установки?
14. Чем установка wheel отличается от установки sdist?
15. Как editable mode связан с исходным деревом и системой импорта?
16. Почему editable-артефакт не является обычным релизным wheel?
17. Чем setuptools отличается от Hatchling?
18. Что проверяет twine check и чего не проверяет?
19. Чем отличаются проект, релиз и файл на PyPI?
20. Почему TestPyPI и PyPI следует рассматривать как отдельные источники?
21. Почему равенство версий не гарантирует равенство байтов артефактов?

---

## 25. Следующий этап

Мы разобрали почти весь базовый стек Python packaging:

```text
Python и imports
        ↓
pip и дистрибутивы
        ↓
venv
        ↓
resolver и lock
        ↓
pyproject.toml
        ↓
build backend, wheel/sdist и публикация
```

Теперь будем разбирать менеджеры, объединяющие несколько этапов в единый workflow.

**Следующая глава: [[07_Uv_Poetry_and_Project_Managers|uv, Poetry, PDM, Hatch и conda]].**

Главная цель следующего этапа — сопоставить знакомые механизмы с командами современных инструментов, а не воспринимать их как самостоятельную магию.

---

## Официальные спецификации и документация

- [PEP 517 — Build backend interface](https://peps.python.org/pep-0517/)
- [PEP 660 — Editable installs](https://peps.python.org/pep-0660/)
- [build — How it works](https://build.pypa.io/en/stable/explanation/how-it-works.html)
- [build — CLI](https://build.pypa.io/en/stable/reference/cli.html)
- [Source distribution format](https://packaging.python.org/en/latest/specifications/source-distribution-format/)
- [Wheel distribution format](https://packaging.python.org/en/latest/specifications/binary-distribution-format/)
- [Setuptools — Data Files Support](https://setuptools.pypa.io/en/latest/userguide/datafiles.html)
- [Hatch — Build configuration](https://hatch.pypa.io/latest/build/)
- [pip — Local project installs](https://pip.pypa.io/en/stable/topics/local-project-installs/)
- [Twine documentation](https://twine.readthedocs.io/en/stable/)
- [Packaging Python Projects](https://packaging.python.org/en/latest/tutorials/packaging-projects/)
- [Using TestPyPI](https://packaging.python.org/en/latest/guides/using-testpypi/)
- [PyPI — Publishing troubleshooting](https://docs.pypi.org/publishing/troubleshooting/)
- [PyPI — Trusted Publishing](https://docs.pypi.org/trusted-publishers/)
