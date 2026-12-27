---
title: "02 — pip, PyPI и Python-дистрибутивы"
tags:
  - python
  - python-engineering
  - pip
  - packaging
  - pypi
aliases:
  - pip and PyPI
  - Python distributions
---

# 02 — pip, PyPI, site-packages, wheel и sdist

[[00_Python_Engineering_Roadmap|Карта курса]] · [[01_Python_Execution_and_Imports|Предыдущая глава: запуск и импорт]] · [[03_Virtual_Environments|Следующая глава: venv]]

> [!abstract] Главный вопрос
> Что реально происходит между выполнением команды `python3 -m pip install idna==3.10` и возможностью написать `import idna`?

Ключевые эксперименты проверены на Linux, CPython 3.12.16, pip 26.3 и дистрибутиве idna 3.10. Версия библиотеки закреплена специально для воспроизводимости эксперимента, а не как рекомендация использовать её в production.

---

## 1. Проблема, которую решает pip

В предыдущей главе мы создали собственный модуль:

```text
my_project/
└── calculator.py
```

И смогли выполнить:

```python
import calculator
```

Потому что Python обнаружил файл по одному из путей поиска.

Но представь, что код другого разработчика находится в удалённом репозитории, состоит из нескольких сотен файлов, имеет зависимости и должен запускаться на разных платформах.

Нам нужно:

1. Найти подходящую версию проекта.
2. Получить дистрибутив.
3. Учесть требования к версии Python и платформе.
4. Разрешить зависимости.
5. При необходимости собрать устанавливаемый архив.
6. Разместить файлы в подходящих директориях.
7. Сохранить сведения об установленной версии и файлах.
8. Сделать импортируемый код доступным через механизмы поиска Python.

Именно здесь появляется pip.

```mermaid
flowchart TD
    A["Исходный код разработчика"] --> B["Дистрибутив: wheel или sdist"]
    B --> C["Индекс пакетов: PyPI"]
    C --> D["pip выбирает и получает дистрибутив"]
    D --> E["Установленные файлы и метаданные"]
    E --> F["Пути поиска Python"]
    F --> G["import"]
```

Не путать роли:

| Сущность | Назначение |
|---|---|
| CPython | Исполняет Python-код. |
| pip | Получает, разрешает зависимости, собирает через backend и устанавливает Python-дистрибутивы. |
| PyPI | Публичный реестр Python-проектов и файлов их релизов. |
| wheel | Готовый к установке формат дистрибутива. |
| sdist | Формат исходного дистрибутива. |
| site-packages | Директория, в которой размещаются установленные Python-пакеты и метаданные. |
| import | Механизм поиска и загрузки модулей в процессе Python. |

---

## 2. Три разных сущности: distribution, import package, project

Это фундаментальное различие всей системы упаковки Python.

| Сущность | Пример | Где используется |
|---|---|---|
| Проект / distribution name | `Pillow` | Индекс, pip, метаданные. |
| Import package | `PIL` | Инструкция `import PIL`. |
| Файл конкретного дистрибутива | `Pillow-...whl` | Загрузка, установка. |

Другие примеры:

| Устанавливаем через pip | Импортируем в Python |
|---|---|
| `beautifulsoup4` | `bs4` |
| `scikit-learn` | `sklearn` |
| `PyYAML` | `yaml` |
| `idna` | `idna` |

В последнем примере имена совпадают. Это соглашение конкретного проекта, а не требование Python.

Один дистрибутив может содержать несколько импортируемых пакетов и модулей, только CLI-команды или иные файлы. Один namespace package может быть распределён между несколькими дистрибутивами.

> [!important]
> Python не обращается к PyPI за модулем при выполнении `import`. pip и механизм импорта работают с разными сущностями.

При обработке имени проекта в индексе применяется нормализация:

- Буквы переводятся в нижний регистр.
- Последовательность дефисов, подчёркиваний и точек заменяется одним дефисом.

Например, `My_Package`, `my.package` и `MY-PACKAGE` нормализуются в `my-package`.

Это не означает, что импорт `import My_Package` будет эквивалентен `import my_package`. Правила имён дистрибутивов не совпадают с правилами импорта.

---

## 3. Что такое pip физически

pip сам является Python-проектом, который установлен для определённого интерпретатора.

### Эксперимент 1 — обнаружить pip

```bash
command -v python3
python3 --version
python3 -m pip --version
command -v pip
pip --version
```

В проверенной среде:

```text
Python 3.12.16
pip 26.3 from /.../lib/python3.12/site-packages/pip (python 3.12)
```

Проверим из Python:

```bash
python3 - <<'PY'
import sys
import pip
from importlib.metadata import version

print("Python:", sys.executable)
print("pip module:", pip.__file__)
print("pip distribution:", version("pip"))
PY
```

Мы обнаруживаем:

1. Исполняемый файл Python.
2. Файл `pip/__init__.py`.
3. Версию установленного дистрибутива pip.

Если выполнить:

```bash
python3 -m pip list
```

то происходит следующее:

- CPython запускает пакет `pip` через механизм `-m`.
- Выполняет код его `__main__.py`.
- CLI pip обрабатывает аргумент `list`.
- pip читает сведения об установленных дистрибутивах в окружении.
- Печатает их имена и версии.

А команда:

```bash
pip list
```

запускает CLI-обёртку, которую нашёл shell по своему `PATH`. Она может относиться к другому Python.

На Linux можно исследовать первую строку такой обёртки, если `pip` является текстовым скриптом:

```bash
file "$(command -v pip)"
head -n 1 "$(command -v pip)"
```

Поэтому во всех экспериментах используем `python3 -m pip`: так pip запускается выбранным интерпретатором.

---

## 4. Куда устанавливаются библиотеки

Перед изучением установки посмотрим на её адреса назначения.

```bash
python3 - <<'PY'
import sys
import sysconfig
import site

print("executable:", sys.executable)
print("prefix:", sys.prefix)
print("base_prefix:", sys.base_prefix)
print("scheme:", sysconfig.get_default_scheme())

for k in ("stdlib", "purelib", "platlib", "scripts", "data"):
    print(k, "->", sysconfig.get_path(k))

print("user site:", site.getusersitepackages())
print("user site enabled:", site.ENABLE_USER_SITE)
print("sys.path:")
print(*sys.path, sep="\n")
PY
```

Сущности схемы установки:

| Ключ | Что предназначен хранить |
|---|---|
| `stdlib` | Стандартную библиотеку Python. |
| `purelib` | Платформонезависимые Python-библиотеки. |
| `platlib` | Платформозависимые библиотеки. |
| `scripts` | Запускаемые команды и скрипты. |
| `data` | Дополнительные файлы данных, размещаемые согласно схеме. |

В проверенной Linux-установке CPython пути `purelib` и `platlib` указывают на одну директорию `.../lib/python3.12/site-packages`. Пути твоей установки покажет команда.

Ключевая связь с первой главой:

- `sysconfig` описывает пути установки.
- `site` участвует в настройке путей импорта во время запуска Python.
- `sys.path` содержит фактические пути поиска модулей в текущем процессе.

Это разные структуры данных, но они связаны через конфигурацию интерпретатора и окружения.

### Почему не ставим учебные зависимости в системный Python

На Linux Python может управляться пакетным менеджером ОС.

```bash
python3 - <<'PY'
import pathlib, sysconfig

marker = pathlib.Path(sysconfig.get_path("stdlib")) / "EXTERNALLY-MANAGED"
print(marker)
print("Marker exists:", marker.exists())
PY
```

Спецификация Externally Managed Environments (PEP 668) позволяет обозначить среду, которую нельзя штатно изменять через pip как обычную пользовательскую установку.

Не используем `sudo pip install` и не обходим защиту через `--break-system-packages`.

Для данного занятия установим библиотеку в отдельную учебную директорию посредством `--target`. В следующей главе создадим настоящий `venv`.

---

## 5. Заводим лабораторную работу

```bash
mkdir -p ~/python-engineering/02-pip
cd ~/python-engineering/02-pip

mkdir -p wheels
mkdir -p target
pwd
```

Целевая структура:

```text
02-pip/
├── wheels/
│   ├── idna-3.10-py3-none-any.whl
│   └── idna-3.10.tar.gz
└── target/
    ├── idna/
    └── idna-3.10.dist-info/
```

Мы специально разделяем:

- `wheels/` — архивы дистрибутивов.
- `target/` — уже установленные файлы.
- Системную установку Python — она остаётся нетронутой.

> [!important]
> Выполняй эксперименты в этой новой директории. Для повторного чистого эксперимента создай новую папку назначения, чтобы не смешивать установленные версии.

---

## 6. PyPI — что на самом деле получает pip

У PyPI существуют разные интерфейсы:

| Интерфейс | Пример | Назначение |
|---|---|---|
| Web-страница проекта | `https://pypi.org/project/idna/` | Описание проекта для человека. |
| Simple Repository API | `https://pypi.org/simple/idna/` | Доступ к индексным сведениям о дистрибутивах. |
| JSON API PyPI | `https://pypi.org/pypi/idna/3.10/json` | Данные о конкретном релизе и его файлах. |
| Файловое хранилище | URL файла из индекса | Получение самого дистрибутива. |

Открываем интерфейс индекса вручную:

```bash
curl -fsSL https://pypi.org/simple/idna/ | head -n 25
```

В HTML-представлении Simple API увидим ссылки на дистрибутивы релизов. В зависимости от формата ответа индекс может использовать структурированное JSON-представление Simple API.

Ссылки могут включать:

- Имя файла.
- URL скачивания.
- Хеш файла.
- Ограничение `Requires-Python`.
- Сведения о yanked-релизах.
- Ссылку или признак доступности метаданных.

Теперь получим данные конкретного релиза отдельным API:

```bash
python3 - <<'PY'
import json
import urllib.request

url = "https://pypi.org/pypi/idna/3.10/json"

with urllib.request.urlopen(url) as response:
    doc = json.load(response)

print("Name:", doc["info"]["name"])
print("Version:", doc["info"]["version"])

for f in doc["urls"]:
    print(f["packagetype"], f["filename"])
PY
```

Ключевой вывод:

```text
Name: idna
Version: 3.10
bdist_wheel idna-3.10-py3-none-any.whl
sdist idna-3.10.tar.gz
```

Вывод двух последних строк не привязан к порядку элементов массива.

> [!note]
> JSON API выше используется нами вручную для изучения PyPI. Стандартный индексный интерфейс для установки pip — Simple Repository API. Не нужно считать URL JSON API обязательным шагом каждого `pip install`.

pip не обязан обращаться именно к PyPI. Он может использовать корпоративный индекс, локальную папку, прямой URL, локальный проект или архив.

---

## 7. Выбираем дистрибутив: что происходит до установки

Допустим, пользователь запускает:

```bash
python3 -m pip install "idna==3.10"
```

pip получает требование:

```text
distribution name: idna
version constraint: ==3.10
```

Дальнейший упрощённый алгоритм:

```mermaid
flowchart TD
    A["Требование idna==3.10"] --> B["Нормализация имени"]
    B --> C["Источники кандидатов"]
    C --> D["Проверка версии проекта"]
    D --> E["Requires-Python и совместимость wheel"]
    E --> F["Получение метаданных кандидатов"]
    F --> G["Разрешение зависимостей и выбор кандидатов"]
    G --> H{"Получен подходящий wheel?"}
    H -->|Да| I["Использовать wheel"]
    H -->|Нет, выбран sdist| J["Сборка wheel через build backend"]
    J --> I
    I --> K["Распределение файлов по схеме установки"]
    K --> L["Запись установленных метаданных"]
```

Порядок является моделью успешной операции. Некоторые этапы выполняются итеративно, а метаданные могут понадобиться до завершения разрешения зависимостей.

На выбор влияют:

- Ограничения версий.
- Версия интерпретатора.
- Поддерживаемые теги совместимости.
- Версии и требования зависимостей.
- Уже установленное состояние окружения.
- Настройки pip и источники кандидатов.

Это не простой алгоритм «выбрать самую новую версию по имени». pip должен найти совместимую комбинацию требований. Подробно — в главе 04.

### Что такое теги wheel

Имя проверенного файла:

```text
idna-3.10-py3-none-any.whl
│    │    │   │    │
│    │    │   │    └─ platform tag
│    │    │   └────── ABI tag
│    │    └────────── Python tag
│    └─────────────── version
└──────────────────── distribution
```

| Часть | Значение |
|---|---|
| `idna` | Имя дистрибутива. |
| `3.10` | Версия. |
| `py3` | Тег семейства Python 3. |
| `none` | Отсутствие требования к конкретному Python ABI. |
| `any` | Отсутствие ограничения по платформе в теге. |

Теги не отменяют независимые ограничения `Requires-Python` и зависимостей.

Пример формата платформозависимого файла:

```text
example-1.0-cp312-cp312-manylinux_2_17_x86_64.whl
```

Это иллюстративное имя, а не конкретный опубликованный проект.

- `cp312` — CPython 3.12.
- Второй `cp312` — тег ABI.
- `manylinux_2_17_x86_64` — тег Linux-платформы с заданными условиями совместимости.

Посмотрим поддерживаемые теги нашей установки:

```bash
python3 -m pip debug --verbose
```

Найди раздел `Compatible tags`. pip сопоставляет теги wheel со списком поддерживаемых тегов среды.

---

## 8. Wheel — исследуем сам архив

### Эксперимент 2 — скачать без установки

```bash
python3 -m pip download \
  --index-url https://pypi.org/simple \
  --no-deps \
  --only-binary=:all: \
  --dest wheels \
  "idna==3.10"
```

Параметры:

- `--index-url` — задаёт основной источник поиска.
- `--no-deps` — не скачивать зависимости.
- `--only-binary=:all:` — принимать только готовые бинарные дистрибутивы формата wheel; слово binary здесь не означает обязательное наличие машинного кода.
- `--dest wheels` — положить архив в указанную директорию.

Проверенный итог загрузки:

```text
Saved ./wheels/idna-3.10-py3-none-any.whl
Successfully downloaded idna
```

```bash
ls -lh wheels
file wheels/idna-3.10-py3-none-any.whl
python3 -m zipfile -l wheels/idna-3.10-py3-none-any.whl
```

Wheel — ZIP-архив со стандартизированной структурой.

Сокращённое содержимое реального wheel:

```text
idna/
├── __init__.py
├── codec.py
├── compat.py
├── core.py
├── idnadata.py
├── intranges.py
├── package_data.py
├── py.typed
└── uts46data.py

idna-3.10.dist-info/
├── LICENSE.md
├── METADATA
├── WHEEL
└── RECORD
```

Уже видны две части:

- `idna/` — содержимое импортируемого пакета.
- `idna-3.10.dist-info/` — сведения об архивном дистрибутиве.

### Читаем метаданные, не распаковывая архив

```bash
python3 - <<'PY'
from zipfile import ZipFile
from email.parser import BytesParser

path = "wheels/idna-3.10-py3-none-any.whl"
prefix = "idna-3.10.dist-info/"

with ZipFile(path) as z:
    print("WHEEL:")
    print(z.read(prefix + "WHEEL").decode())

    metadata = BytesParser().parsebytes(z.read(prefix + "METADATA"))

    for key in ["Metadata-Version", "Name", "Version", "Requires-Python"]:
        print(key + ":", metadata[key])

    print("Requires-Dist:", metadata.get_all("Requires-Dist", []))
    print("Provides-Extra:", metadata.get_all("Provides-Extra", []))

    print("RECORD — первые 5 строк:")
    print(*z.read(prefix + "RECORD").decode().splitlines()[:5], sep="\n")
PY
```

В реальном архиве:

```text
Wheel-Version: 1.0
Generator: flit 3.9.0
Root-Is-Purelib: true
Tag: py3-none-any
```

Ключевые поля `METADATA`:

```text
Name: idna
Version: 3.10
Requires-Python: >=3.6
```

`Requires-Dist` содержит декларации зависимостей, включая зависимости, предназначенные для дополнительной группы `all`. У базовой установки idna 3.10 нет обязательных runtime-зависимостей.

| Файл | Содержание |
|---|---|
| `METADATA` | Имя, версия, требования к Python, зависимости, описание и другие поля проекта. |
| `WHEEL` | Формат wheel, генератор, совместимые теги и тип размещения корневых файлов. |
| `RECORD` | Список файлов архива с хешами и размерами, где это применимо. |

Структура wheel также допускает директорию `{distribution}-{version}.data/`, позволяющую распределить файлы по другим категориям схемы установки: scripts, data, headers, purelib и platlib.

---

## 9. sdist — чем он отличается от wheel

sdist — исходный дистрибутив. Реальный архив idna 3.10:

```text
idna-3.10.tar.gz
```

### Эксперимент 3 — скачать именно исходный архив

Используем JSON API и стандартную библиотеку Python, чтобы получить опубликованный файл напрямую, не запуская процесс подготовки сборки.

```bash
python3 - <<'PY'
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

api_url = "https://pypi.org/pypi/idna/3.10/json"

with urlopen(api_url, timeout=30) as r:
    doc = json.load(r)

entry = next(
    f for f in doc["urls"]
    if f["packagetype"] == "sdist"
)

with urlopen(entry["url"], timeout=30) as r:
    content = r.read()

actual = hashlib.sha256(content).hexdigest()
expected = entry["digests"]["sha256"]

if actual != expected:
    raise ValueError("SHA-256 mismatch")

path = Path("wheels") / entry["filename"]
path.write_bytes(content)

print(path)
print("SHA-256 verified")
PY
```

Вывод:

```text
wheels/idna-3.10.tar.gz
SHA-256 verified
```

Хеш позволяет проверить, что полученные байты совпадают с хешем, указанным в метаданных PyPI. Это не самостоятельное доказательство безопасности кода.

```bash
tar -tzf wheels/idna-3.10.tar.gz
tar -xOzf wheels/idna-3.10.tar.gz idna-3.10/pyproject.toml
```

Обнаруживаем:

```text
idna-3.10/
├── idna/
├── tests/
├── pyproject.toml
├── README.rst
├── HISTORY.rst
└── LICENSE.md
```

В реальном архиве есть и другие файлы.

Сравнение:

| Характеристика | Wheel | sdist |
|---|---|---|
| Формат | ZIP с расширением `.whl` | Стандартизированный архив исходного проекта `.tar.gz` |
| Предназначение | Готовый к установке дистрибутив | Исходные файлы для сборки |
| Метаданные | `.dist-info/METADATA` | `PKG-INFO` и метаданные стандартного исходного дистрибутива |
| Сборка во время установки | Не требуется | Требуется подготовка и сборка wheel |
| Компилируемые компоненты | Могут уже содержаться | Могут требовать компиляции |
| Зависимости сборки | Для установки готового wheel не нужны | Могут понадобиться build requirements |

### Что делает pip при установке sdist

```mermaid
flowchart TD
    A["sdist"] --> B["Извлечение исходного проекта"]
    B --> C["Определение системы сборки"]
    C --> D["Подготовка среды сборки"]
    D --> E["Вызов build backend"]
    E --> F["Wheel"]
    F --> G["Установка"]
```

В современных проектах параметры системы сборки читаются из `pyproject.toml`.

pip — frontend для установки и подготовки сборки. Он вызывает backend, например setuptools, hatchling или flit, через стандартизированные интерфейсы. Если сборка требует компилятор и системные заголовки, их отсутствие может привести к ошибке.

Не путать:

- Build dependencies — нужны для создания дистрибутива.
- Runtime dependencies — нужны установленному проекту при работе.

> [!warning]
> Сборка неизвестного исходного проекта означает исполнение кода сборки. Не запускай установку или сборку недоверенных дистрибутивов. Даже wheel сам по себе не гарантирует безопасность кода.

Сборку собственной библиотеки подробно изучим на этапе 06.

---

## 10. Установка wheel в отдельный каталог

### Эксперимент 4 — установить из локального файла

Вернёмся к скачанному wheel. Теперь установка не требует обращения к индексу:

```bash
python3 -m pip install \
  --no-index \
  --find-links=wheels \
  --no-deps \
  --target=target \
  "idna==3.10"
```

Проверенный вывод:

```text
Looking in links: wheels
Processing ./wheels/idna-3.10-py3-none-any.whl
Installing collected packages: idna
Successfully installed idna-3.10
```

- `--no-index` — исключает использование пакетных индексов.
- `--find-links=wheels` — разрешает поиск локальных архивов в этой директории.
- `--no-deps` — пропускает установку зависимостей.
- `--target=target` — размещает установленные файлы в указанной папке.

В данном эксперименте готовый wheel уже существует и не требует сборки. Для idna 3.10 отключение зависимостей допустимо, поскольку базовый проект не имеет обязательных runtime-зависимостей. У других проектов это может привести к неполной установке.

Посмотрим результат:

```bash
ls -la target
find target -maxdepth 2 -type f | sort
```

Сокращённая структура:

```text
target/
├── idna/
│   ├── __init__.py
│   ├── core.py
│   ├── codec.py
│   └── __pycache__/
└── idna-3.10.dist-info/
    ├── INSTALLER
    ├── LICENSE.md
    ├── METADATA
    ├── RECORD
    ├── REQUESTED
    └── WHEEL
```

Что изменилось по сравнению с архивом:

- Файлы распакованы.
- pip добавил сведения об установщике.
- pip зафиксировал факт явного запроса проекта в `REQUESTED` в проверенной установке.
- `RECORD` обновлён с учётом установленных файлов.
- В проверенной установке созданы файлы кеша байткода `.pyc`.

### Установка не равна импорту

```bash
python3 -c 'import sys; print(sys.path)'
```

Наша директория `target/` не обязана находиться в `sys.path`.

pip поместил файлы на диск, но не добавил эту произвольную директорию в пути всех будущих Python-процессов.

Используем механизм из главы 01:

```bash
PYTHONPATH="$PWD/target" python3 - <<'PY'
import idna

print(idna.__file__)
print(idna.__version__)
print(idna.encode("пример.рф"))
PY
```

Проверенный результат:

```text
/.../02-pip/target/idna/__init__.py
3.10
b'xn--e1afmkfd.xn--p1ai'
```

Точный путь будет отличаться на твоей машине.

Цепочка завершилась:

```mermaid
flowchart LR
    A["wheel"] --> B["pip install --target"]
    B --> C["target/idna"]
    D["PYTHONPATH"] --> E["sys.path"]
    E --> F["PathFinder"]
    C --> F
    F --> G["Объект модуля idna"]
```

Обычная установка в `site-packages` работает за счёт того, что соответствующая директория уже включается в стандартные пути поиска Python. В нашем случае мы добавили путь сами ради изолированного эксперимента.

---

## 11. `.dist-info` — база сведений об установленных дистрибутивах

### Изучаем установленные метаданные

```bash
ls -la target/idna-3.10.dist-info
cat target/idna-3.10.dist-info/INSTALLER
cat target/idna-3.10.dist-info/WHEEL
head -n 8 target/idna-3.10.dist-info/RECORD
```

`INSTALLER`:

```text
pip
```

Реальная строка `RECORD` для исходного файла:

```text
idna/__init__.py,sha256=MPqNDLZbXqGaNdXxAFhiqFPKEQXju2jNQhCey6-5eJM,868
```

Формат записи:

```text
relative/path,hash,size
```

- Путь относительно соответствующего расположения метаданных.
- Алгоритм хеширования и значение в URL-safe Base64 без завершающего padding.
- Размер файла в байтах.
- Для некоторых записей хеш и размер отсутствуют. Сам `RECORD` не содержит собственного хеша.

### Эксперимент 5 — проверить файл по RECORD

```bash
python3 - <<'PY'
import csv
import hashlib
import base64
from pathlib import Path

root = Path("target")

with (root / "idna-3.10.dist-info" / "RECORD").open(
    newline="", encoding="utf-8"
) as f:
    row = next(r for r in csv.reader(f) if r[0] == "idna/__init__.py")

path, expected_hash, expected_size = row
algorithm, encoded_digest = expected_hash.split("=", 1)

raw = (root / path).read_bytes()

actual_digest = base64.urlsafe_b64encode(
    hashlib.new(algorithm, raw).digest()
).decode().rstrip("=")

print("File:", path)
print("Size matches:", len(raw) == int(expected_size))
print("Hash matches:", actual_digest == encoded_digest)
PY
```

Результат для неизменённого файла:

```text
File: idna/__init__.py
Size matches: True
Hash matches: True
```

`RECORD` используется инструментами управления установленными файлами, в том числе при удалении поддерживаемого установщиком проекта. Однако он не является активным механизмом проверки каждого импорта и не заставляет CPython проверять хеш файла при загрузке модуля.

### Как pip получает список установленных проектов

```bash
python3 -m pip list --path "$PWD/target"
```

Ожидаемый результат:

```text
Package Version
------- -------
idna    3.10
```

Подробная информация:

```bash
PYTHONPATH="$PWD/target" python3 -m pip show idna
PYTHONPATH="$PWD/target" python3 -m pip show -f idna
```

Проверь:

```text
Name: idna
Version: 3.10
Location: /.../02-pip/target
```

Полный вывод зависит от других установленных в окружении проектов.

Дополнительная команда для машинно-читаемого представления:

```bash
python3 -m pip inspect --path "$PWD/target" > installed.json
python3 -m json.tool installed.json
```

Установленные сведения также доступны без pip — через стандартную библиотеку.

```bash
PYTHONPATH="$PWD/target" python3 - <<'PY'
from importlib import metadata
import idna

dist = metadata.distribution("idna")

print("import file:", idna.__file__)
print("distribution version:", metadata.version("idna"))
print("Name:", dist.metadata["Name"])
print("Requires-Python:", dist.metadata["Requires-Python"])
print("Installer:", dist.read_text("INSTALLER").strip())

for f in dist.files or []:
    if str(f).endswith("__init__.py"):
        print("Recorded file:", f)
        print("Location:", dist.locate_file(f))
PY
```

Ключевые результаты:

```text
distribution version: 3.10
Name: idna
Requires-Python: >=3.6
Installer: pip
Recorded file: idna/__init__.py
```

Важно:

- `importlib.metadata.version("idna")` получает версию дистрибутива из метаданных.
- `idna.__version__` — атрибут импортированного пакета, предоставляемый самим проектом.
- Наличие `__version__` не является обязательным.
- Установленный дистрибутив и фактически импортированный модуль могут оказаться несогласованными, если пути поиска или файлы изменены вручную.

### Эксперимент 6 — код без метаданных

Создадим отдельную пустую учебную директорию с одним файлом:

```bash
mkdir -p standalone
printf 'VALUE = 100\n' > standalone/lesson_demo_module.py

PYTHONPATH="$PWD/standalone" python3 - <<'PY'
import lesson_demo_module
from importlib.metadata import version, PackageNotFoundError

print(lesson_demo_module.VALUE)

try:
    print(version("lesson_demo_module"))
except PackageNotFoundError:
    print("Distribution metadata not found")
PY
```

Вывод в среде без одноимённого установленного проекта:

```text
100
Distribution metadata not found
```

Это окончательно показывает: возможность импорта и наличие оформленного установленного дистрибутива — разные вещи.

---

## 12. Зависимости: первый взгляд

Когда мы попросили установить `idna==3.10`, то использовали проект без обязательных runtime-зависимостей. Теперь посмотрим, почему pip нужен resolver.

```bash
python3 -m pip install \
  --dry-run \
  --ignore-installed \
  --report plan.json \
  "requests==2.32.5"
```

Команда планирует установку, но не устанавливает итоговые проекты в текущее окружение. pip может скачивать метаданные, выполнять разрешение зависимостей и подготавливать сборки, если это требуется.

```bash
python3 - <<'PY'
import json

with open("plan.json", encoding="utf-8") as f:
    report = json.load(f)

for item in report["install"]:
    meta = item["metadata"]
    print(
        meta["name"], meta["version"],
        "explicit" if item["requested"] else "dependency"
    )
PY
```

Принципиальный результат:

- requests — явно запрошенный проект.
- Другие проекты — выбранные зависимости.
- Точные выбранные версии отражают состояние индекса, ограничения совместимости, настройки и время запуска.

Почему это непростая задача:

```mermaid
flowchart TD
    A["Проект A"] -->|требует B определённой версии| B["B"]
    A --> C["C"]
    C -->|тоже требует B| B
```

Нужно подобрать одну допустимую версию B, удовлетворяющую применимым ограничениям A и C. Если ограничения несовместимы, resolver должен найти другую комбинацию кандидатов или завершиться ошибкой.

Подробное разрешение конфликтов, транзитивные зависимости и фиксацию версий изучим на этапе 04.

---

## 13. pip: основные операции и их эффект

| Команда | Что происходит |
|---|---|
| `python3 -m pip list` | Показывает найденные установленные дистрибутивы. |
| `python3 -m pip show NAME` | Читает сведения об установленном проекте. |
| `python3 -m pip download NAME` | Получает выбранные дистрибутивы; для исходников может потребоваться подготовка метаданных. |
| `python3 -m pip install NAME` | Разрешает требования и устанавливает выбранные проекты. |
| `python3 -m pip install file.whl` | Устанавливает локальный wheel; при необходимости разрешает зависимости. |
| `python3 -m pip check` | Проверяет совместимость требований установленных проектов. |
| `python3 -m pip inspect` | Создаёт JSON-отчёт об установленных проектах. |
| `python3 -m pip cache dir` | Показывает директорию кеша pip. |
| `python3 -m pip cache info` | Показывает сведения о кеше. |
| `python3 -m pip uninstall NAME` | Удаляет файлы проекта из выбранного окружения, если установка поддерживает такой способ удаления. |

> [!warning]
> В лаборатории не запускай `pip uninstall idna` без изолированного виртуального окружения. В системной среде уже может быть установлена другая версия idna. Наша учебная установка находится в контролируемой папке `target/`; её можно исследовать или удалить как отдельную учебную директорию после проверки пути.

В следующей главе `venv` позволит безопасно выполнять обычные установки и удаления, не затрагивая другие проекты.

### Не путать кеши и артефакты

| Хранилище | Содержимое |
|---|---|
| pip cache | Повторно используемые HTTP-данные и кешированные wheel. |
| `wheels/` | Дистрибутивы, скачанные нами для лаборатории. |
| `site-packages` / `target/` | Установленные файлы проектов. |
| `__pycache__` | Кешированный байткод отдельных модулей. |
| `sys.modules` | Объекты уже зарегистрированных модулей в памяти процесса. |

---

## 14. Главное — весь путь от PyPI до объекта модуля

```mermaid
flowchart TD
    A["python3 -m pip install idna==3.10"] --> B["Требование проекта"]
    B --> C["Поиск кандидатов в индексе"]
    C --> D["Выбор wheel / sdist и метаданных"]
    D --> E["Dependency resolver"]
    E --> F["Получение готового wheel или сборка"]
    F --> G["Установленные файлы idna/"]
    F --> H["idna-3.10.dist-info/"]
    H --> I["pip и importlib.metadata"]
    G --> J["PathFinder по путям поиска"]
    K["import idna"] --> J
    J --> L["Loader"]
    L --> M["Объект модуля idna"]
    M --> N["sys.modules"]
```

После установки pip может завершить свой процесс. Он не должен работать в фоне, чтобы приложение использовало установленную библиотеку.

Когда приложение запускается, Python:

1. Инициализирует свою среду.
2. Формирует пути поиска.
3. Получает инструкцию `import idna`.
4. Проверяет механизм импорта, включая `sys.modules`.
5. Находит пакет по доступным путям.
6. Создаёт объект модуля.
7. Исполняет код загрузки.
8. Связывает имя `idna` с объектом модуля.

Интерпретатор здесь использует установленный код, а не архивный релиз на PyPI.

---

## 15. Практика и контроль понимания

### Обязательная лабораторная работа

- [ ] Сравнить версии pip и Python в командах `pip --version` и `python3 -m pip --version`.
- [ ] Вывести значения `sysconfig.get_path("purelib")` и `sys.path`.
- [ ] Найти колесо и исходный архив одной версии через PyPI.
- [ ] Скачать wheel и проверить его ZIP-структуру.
- [ ] Вывести `WHEEL`, `METADATA` и первые строки `RECORD`.
- [ ] Скачать sdist через JSON API и проверить SHA-256.
- [ ] Сравнить содержимое wheel и sdist.
- [ ] Установить wheel с параметром `--target`, не изменяя системную среду.
- [ ] Добавить учебную директорию в `PYTHONPATH` одного процесса.
- [ ] Проверить реальный путь импорта через `idna.__file__`.
- [ ] Прочитать установленную версию через `importlib.metadata`.
- [ ] Сверить хеш файла с установленным `RECORD`.
- [ ] Создать и изучить план установки с транзитивными зависимостями.

### Вопросы

1. Что именно устанавливает pip: импортируемый модуль или дистрибутив?
2. Чем distribution name отличается от import package name?
3. Что происходит при выполнении `python3 -m pip`?
4. Какие данные pip получает из пакетного индекса?
5. Почему wheel имеет три тега совместимости?
6. Чем отличаются wheel и sdist на уровне файлов?
7. Почему pip не всегда сам выполняет сборку?
8. Что хранится в `.dist-info`?
9. Почему наличие `.dist-info` не является обязательным для простого импорта локального файла?
10. Что означает `Requires-Dist` и зачем pip читает это поле?
11. Почему установленный через `--target` пакет не всегда доступен для импорта?
12. Чем pip cache отличается от `__pycache__` и `sys.modules`?
13. Должен ли pip оставаться запущенным после установки?
14. Что произойдёт, если две директории в `sys.path` содержат одноимённый пакет?
15. В какой момент появляется настоящий объект модуля в памяти?

### Самостоятельное задание

Выбери небольшой pure-Python проект с фиксированной версией и повтори весь цикл из новой лабораторной директории:

1. Найди имя дистрибутива.
2. Определи имя импортируемого пакета.
3. Скачай wheel.
4. Изучи теги и метаданные.
5. Установи в отдельную папку.
6. Проверь `RECORD`.
7. Импортируй пакет.
8. Покажи путь загруженного файла.
9. Объясни путь каждой участвовавшей сущности.

---

## 16. Переход к следующим темам

Мы умеем устанавливать дистрибутивы, но возникает архитектурная проблема.

```mermaid
flowchart TD
    A["Проект A"] --> B["Одна установка Python"]
    C["Проект B"] --> B
    A --> D["Нужна зависимость X версии 1"]
    C --> E["Нужна зависимость X версии 2"]
    D --> F["Конфликт общей среды"]
    E --> F
```

Ручная папка `target/` позволила безопасно провести эксперимент, но нам нужна стандартная структура со своим интерпретатором для запуска, своими путями установки и собственными зависимостями.

**Следующий этап: [[03_Virtual_Environments|Virtual environments]] — устройство venv, pyvenv.cfg, bin, site-packages, sys.prefix, активация и выбор Python.**

---

## Официальные спецификации и документация

- [pip install — документация pip](https://pip.pypa.io/en/stable/cli/pip_install/)
- [Dependency Resolution](https://pip.pypa.io/en/stable/topics/dependency-resolution/)
- [Build System Interface](https://pip.pypa.io/en/stable/reference/build-system/)
- [Simple Repository API](https://packaging.python.org/en/latest/specifications/simple-repository-api/)
- [Wheel distribution format](https://packaging.python.org/en/latest/specifications/binary-distribution-format/)
- [Source distribution format](https://packaging.python.org/en/latest/specifications/source-distribution-format/)
- [Recording installed projects](https://packaging.python.org/en/latest/specifications/recording-installed-packages/)
- [Externally Managed Environments](https://packaging.python.org/en/latest/specifications/externally-managed-environments/)
- [Python importlib.metadata](https://docs.python.org/3/library/importlib.metadata.html)
- [Python sysconfig](https://docs.python.org/3/library/sysconfig.html)
