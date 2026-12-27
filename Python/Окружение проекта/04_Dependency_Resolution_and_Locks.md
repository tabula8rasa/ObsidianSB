---
title: "04 — Разрешение зависимостей и воспроизводимость"
tags:
  - python
  - python-engineering
  - dependencies
  - dependency-resolution
  - pip-tools
  - lock-files
aliases:
  - Dependency resolution
  - Requirements and lock files
---

# 04 — Зависимости, resolver, requirements.txt и lock-файлы

[[00_Python_Engineering_Roadmap|Карта курса]] · [[03_Virtual_Environments|Предыдущая глава: venv]] · [[05_Pyproject_TOML|Следующая глава: pyproject.toml]]

> [!abstract] Главный вопрос
> Как из набора требований вида `A>=1,<3`, `B==1.0` и зависимостей этих проектов получить непротиворечивый и воспроизводимый набор конкретных дистрибутивов?

Основная лабораторная работа проверена на Linux, CPython 3.12.16, pip 26.3. Для pip-tools проверена отдельная комбинация pip-tools 7.5.2 и pip 25.3. Используем закреплённые версии инструментов для повторения эксперимента.

---

## 1. Проблема, которую не решает venv

В главе 03 мы создали два независимых окружения:

```text
Project A                   Project B
.venv-a/                    .venv-b/
└── idna 3.10               └── idna 3.11
```

Мы решили проблему изоляции. Но ещё не решили проблему воспроизводимости.

Допустим, два разработчика получили одинаковый исходный код и выполнили одну и ту же команду:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install requests
```

Первый запускает команду сегодня. Второй — после публикации новых релизов.

Одна команда не гарантирует один и тот же результат: меняются доступные версии, метаданные, совместимость платформ, Python и политика источников пакетов.

Даже если закрепить версию requests:

```bash
.venv/bin/python -m pip install requests==2.32.5
```

мы закрепили версию **одного** дистрибутива. Его зависимости могут иметь допустимые диапазоны версий.

```mermaid
flowchart TD
    R["requests == 2.32.5"] --> A["charset-normalizer >=2, <4"]
    R --> B["idna >=2.5, <4"]
    R --> C["urllib3 >=1.21.1, <3"]
    R --> D["certifi >=2017.4.17"]
```

Это обязательные runtime-требования реального requests 2.32.5. Дополнительные зависимости extras не показаны на схеме.

**Изоляция** отвечает на вопрос, где хранить зависимости.  
**Разрешение зависимостей** — какие версии установить.  
**Фиксация результата** — как повторить выбранную комбинацию.

---

## 2. Requirement, candidate, dependency и distribution

Разделяем четыре сущности:

| Сущность | Пример | Содержание |
|---|---|---|
| Requirement — требование | `idna>=2.5,<4` | Имя проекта и условия совместимости. |
| Candidate — кандидат | `idna 3.10` | Конкретная версия проекта, рассматриваемая resolver. |
| Dependency — зависимость | requests требует idna | Связь между проектом и требованием к другому проекту. |
| Distribution artifact — артефакт | `idna-3.10-py3-none-any.whl` | Конкретный файл, который устанавливается или используется при построении. |

Один кандидат по имени и версии может быть представлен разными файлами:

- Wheel для Linux x86-64.
- Wheel для Windows.
- Wheel для другого Python ABI.
- Платформонезависимый wheel.
- sdist.

Поэтому фиксация версии и фиксация конкретного архива — не одно и то же.

---

## 3. Прямые и транзитивные зависимости

Представим, что приложение импортирует пакет A.

A требует B и C. C требует D.

```mermaid
flowchart TD
    APP["Мой проект"] --> A["A — прямая зависимость"]
    A --> B["B — транзитивная"]
    A --> C["C — транзитивная"]
    C --> D["D — транзитивная"]
```

- Прямая зависимость определяется требованиями самого проекта или команды установки.
- Транзитивная зависимость появляется из требований других зависимостей.
- Один проект может быть одновременно прямой и транзитивной зависимостью.

Например, приложение явно требует A и B, а A также требует B. Тогда B не должна автоматически исчезать из списка прямых требований только потому, что она уже требуется A.

Важно:

- Инструкция `import` сама по себе не декларирует зависимости дистрибутива.
- pip не анализирует произвольно все конструкции import в исходном коде, чтобы сформировать граф.
- Для установленного дистрибутива требования записаны в его Core Metadata, прежде всего в полях `Requires-Dist`.
- Позднее в главе 05 мы научимся декларировать требования в `pyproject.toml`.

### Практика на реальной библиотеке

Создай папку и venv:

```bash
mkdir -p ~/python-engineering/04-dependencies
cd ~/python-engineering/04-dependencies
python3 -m venv .venv
```

Попросим pip определить план установки, не устанавливая итоговые пакеты:

```bash
.venv/bin/python -m pip install \
  --dry-run \
  --ignore-installed \
  --report real-plan.json \
  requests==2.32.5
```

- `--dry-run` — не выполнять итоговую установку проектов.
- `--ignore-installed` — строить план без учёта уже установленных проектов.
- `--report` — сохранить отчёт о выбранных кандидатах в JSON.

Команда всё равно выполняет работу resolver, получает метаданные и при необходимости подготавливает сборку. Dry run не является механизмом безопасности для неизвестных исходных дистрибутивов.

Прочтём отчёт:

```bash
.venv/bin/python - <<'PY'
import json

with open("real-plan.json", encoding="utf-8") as f:
    report = json.load(f)

for item in report["install"]:
    meta = item["metadata"]
    kind = "explicit" if item["requested"] else "dependency"
    print(meta["name"], meta["version"], kind)

    if meta["name"].lower() == "requests":
        print("Requirements:")
        for requirement in meta.get("requires_dist", []):
            print(" ", requirement)
PY
```

В проверенном плане requests 2.32.5 отмечен как явно запрошенный проект, а следующие четыре проекта выбраны как зависимости:

```text
charset-normalizer
idna
urllib3
certifi
```

Выбранные версии зависимостей отражают состояние индекса, версию Python и платформу на момент запуска. Файл `real-plan.json` содержит точные значения для твоего эксперимента.

Среди требований requests:

```text
charset_normalizer<4,>=2
idna<4,>=2.5
urllib3<3,>=1.21.1
certifi>=2017.4.17
```

`--report` позволяет исследовать результат разрешения. Этот JSON не является requirements-файлом или стандартным lock-файлом и не предназначен для прямого использования через `pip install -r report.json`.

---

## 4. Версии Python-проектов: PEP 440

Resolver не сравнивает версии как обычные строки.

Например:

```text
1.10 > 1.2
```

При строковом сравнении результат может оказаться другим. Python packaging использует правила нормализации и сравнения версий.

### Основные формы specification

| Запись | Значение |
|---|---|
| `lib==1.4.2` | Закрепляет версию 1.4.2 по правилам сравнения версий. |
| `lib>=1.4` | Нижняя граница. |
| `lib<2` | Верхняя граница, исключая 2. |
| `lib>=1.4,<2` | Пересечение двух ограничений. |
| `lib!=1.5.0` | Исключает указанную версию. |
| `lib==1.4.*` | Сопоставление по префиксу выпуска. |
| `lib~=1.4` | Совместимый диапазон: `>=1.4,==1.*`. |
| `lib~=1.4.2` | Совместимый диапазон: `>=1.4.2,==1.4.*`. |

Правила сравнения предварительных, post- и локальных версий задаются спецификацией отдельно. Не следует считать `~=` доказательством фактической обратной совместимости API: это только выбранная автором диапазона политика.

### Типы версий

```text
1.0.dev1
1.0a1
1.0b1
1.0rc1
1.0
1.0.post1
1.0.1
```

В порядке этих примеров:

- development release;
- alpha;
- beta;
- release candidate;
- final release;
- post release;
- более новый финальный выпуск.

Отдельные формы используют epoch и локальные идентификаторы версий.

### Пересечение требований

Пусть:

```text
A требует X >=1.2,<2
B требует X >=1.5,<3
```

Общий диапазон:

```text
X >=1.5,<2
```

Если в индексе представлены версии 1.5, 1.8 и 2.0, то среди них допустимы 1.5 и 1.8, но не 2.0.

```mermaid
flowchart LR
    A["A: от 1.2 до 2"] --> C["Пересечение: от 1.5 до 2"]
    B["B: от 1.5 до 3"] --> C
    C --> D["Кандидаты: 1.5, 1.8"]
```

Это упрощённое представление диапазонов обычных финальных версий. Реальный resolver дополнительно проверяет метаданные, Python, платформу, существование дистрибутивов и другие требования.

---

## 5. PEP 508: имя, версия, extras и environment markers

Требование может содержать не только версии.

```text
requests[socks]>=2.32,<3; python_version >= "3.9"
```

Разбираем:

| Часть | Назначение |
|---|---|
| `requests` | Имя дистрибутива. |
| `[socks]` | Extra — запрос дополнительных зависимостей. |
| `>=2.32,<3` | Допустимый диапазон версий. |
| `; python_version >= "3.9"` | Условие применимости требования. |

### Extras

Extra включает дополнительный набор зависимостей данного дистрибутива.

Для requests 2.32.5 в метаданных присутствует требование:

```text
PySocks!=1.5.7,>=1.5.6; extra == "socks"
```

При запросе:

```bash
.venv/bin/python -m pip install "requests[socks]==2.32.5"
```

resolver учитывает также зависимости extra `socks`.

Extra не является отдельной версией requests и не добавляет автоматически одноимённый Python-модуль.

### Environment markers

Например:

```text
pywin32; sys_platform == "win32"
importlib-metadata; python_version < "3.10"
```

Условия определяют, включается ли соответствующее требование в граф для конкретной среды.

Отсюда важный вывод: список зависимостей для приложения на Python 3.9 и 3.12 или Linux и Windows не обязан совпадать.

---

## 6. Что делает resolver pip

Задача resolver — выбрать допустимый набор кандидатов, удовлетворяющий всем применимым требованиям.

На вход:

- Явно запрошенные требования.
- Ограничения из constraints.
- Состояние установленной среды, если оно учитывается.
- Доступные источники дистрибутивов.
- Информация о Python и платформе.

В процессе:

- Получает кандидатов.
- Проверяет ограничения.
- Читает метаданные.
- Добавляет новые требования из зависимостей.
- Исключает кандидатов, создающих конфликт.
- При необходимости возвращается к более ранним выборам.

На выход:

- Непротиворечивый набор выбранных проектов и версий.
- Либо ошибка невозможности разрешения.

```mermaid
flowchart TD
    A["Корневые требования"] --> B["Получить кандидатов"]
    B --> C["Выбрать кандидат"]
    C --> D["Прочитать Requires-Dist"]
    D --> E["Добавить требования к графу"]
    E --> F{"Конфликт?"}
    F -->|Да| G["Backtracking: изменить выбор"]
    G --> B
    F -->|Нет| H{"Все требования разрешены?"}
    H -->|Нет| B
    H -->|Да| I["План установки"]
```

Это логическая схема, а не буквальная реализация внутренних вызовов. pip использует resolver с поддержкой backtracking; точный порядок выбора зависит от версии и алгоритма.

Важная деталь: pip узнаёт часть зависимостей лишь при получении метаданных очередного кандидата. Для sdist получение метаданных может потребовать дополнительных действий системы сборки.

---

## 7. Детерминированная лаборатория: строим локальный граф

Чтобы понять resolver без нестабильных изменений PyPI, создадим собственный набор маленьких wheel-архивов.

**Только учебные пакеты, не реальные библиотеки.** Все операции установки этих файлов будут выполняться с `--no-index`.

Граф:

| Дистрибутив | Версия | Требования |
|---|---:|---|
| lab-left | 2.0 | lab-shared >=2,<3 |
| lab-left | 1.0 | lab-shared >=1,<2 |
| lab-right | 1.0 | lab-shared ==1.5 |
| lab-shared | 1.5 | Нет |
| lab-shared | 2.5 | Нет |
| lab-unused | 1.0 | Нет |

```mermaid
flowchart TD
    L2["lab-left 2.0"] --> S2["lab-shared >=2,<3"]
    L1["lab-left 1.0"] --> S1["lab-shared >=1,<2"]
    R["lab-right 1.0"] --> E["lab-shared ==1.5"]
    S1 --> X["Допустимый общий кандидат: 1.5"]
    E --> X
    S2 --> Y["Конфликт с ==1.5"]
```

### Подготовка файлов

Если ещё не создано окружение:

```bash
mkdir -p ~/python-engineering/04-dependencies
cd ~/python-engineering/04-dependencies
python3 -m venv .venv
```

Создай файл `make_lab_wheels.py`:

```python
import base64
import csv
import hashlib
import io
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

out = Path("wheelhouse")
out.mkdir(exist_ok=True)


def make(name, version, requires=()):
    module = name.replace("-", "_")
    info = f"{module}-{version}.dist-info"

    metadata = [
        "Metadata-Version: 2.1",
        f"Name: {name}",
        f"Version: {version}",
        "Requires-Python: >=3.9",
        *[f"Requires-Dist: {r}" for r in requires],
        "",
        "",
    ]

    files = {
        f"{module}/__init__.py": (
            f'__version__ = "{version}"\n'.encode()
        ),
        f"{info}/METADATA": "\n".join(metadata).encode(),
        f"{info}/WHEEL": (
            "Wheel-Version: 1.0\n"
            "Generator: course-fixture\n"
            "Root-Is-Purelib: true\n"
            "Tag: py3-none-any\n"
        ).encode(),
    }

    rows = []

    for path, data in files.items():
        digest = base64.urlsafe_b64encode(
            hashlib.sha256(data).digest()
        ).decode().rstrip("=")

        rows.append((path, f"sha256={digest}", str(len(data))))

    record = f"{info}/RECORD"
    rows.append((record, "", ""))

    buffer = io.StringIO(newline="")
    csv.writer(buffer).writerows(rows)
    files[record] = buffer.getvalue().encode()

    wheel = out / f"{module}-{version}-py3-none-any.whl"

    with ZipFile(wheel, "w", ZIP_DEFLATED) as z:
        for path, data in files.items():
            z.writestr(path, data)

    print(wheel)


make("lab-shared", "1.5")
make("lab-shared", "2.5")
make("lab-left", "1.0", ["lab-shared>=1,<2"])
make("lab-left", "2.0", ["lab-shared>=2,<3"])
make("lab-right", "1.0", ["lab-shared==1.5"])
make("lab-unused", "1.0")
```

Запуск:

```bash
.venv/bin/python make_lab_wheels.py
ls wheelhouse
```

Результат:

```text
lab_shared-1.5-py3-none-any.whl
lab_shared-2.5-py3-none-any.whl
lab_left-1.0-py3-none-any.whl
lab_left-2.0-py3-none-any.whl
lab_right-1.0-py3-none-any.whl
lab_unused-1.0-py3-none-any.whl
```

Этот генератор не заменяет стандартный build backend. Он формирует минимальные корректные wheel-файлы исключительно для изучения resolver. Реальную упаковку проекта изучим на этапе 06.

Ключевой файл — `METADATA`, в котором мы указываем `Requires-Dist`.

Проверка:

```bash
.venv/bin/python - <<'PY'
from zipfile import ZipFile

with ZipFile("wheelhouse/lab_left-2.0-py3-none-any.whl") as z:
    print(z.read("lab_left-2.0.dist-info/METADATA").decode())
PY
```

Вывод:

```text
Metadata-Version: 2.1
Name: lab-left
Version: 2.0
Requires-Python: >=3.9
Requires-Dist: lab-shared>=2,<3
```

---

## 8. Backtracking: resolver исправляет первоначальный выбор

Создаём файл `requirements.in`:

```text
lab-left>=1,<3
lab-right==1.0
```

Запускаем:

```bash
.venv/bin/python -m pip install \
  --no-index \
  --find-links=wheelhouse \
  --dry-run \
  --ignore-installed \
  --report plan.json \
  -r requirements.in
```

Проверенный сокращённый вывод pip 26.3:

```text
Processing ./wheelhouse/lab_left-2.0-py3-none-any.whl
Processing ./wheelhouse/lab_right-1.0-py3-none-any.whl
Processing ./wheelhouse/lab_shared-1.5-py3-none-any.whl
Processing ./wheelhouse/lab_left-1.0-py3-none-any.whl
Would install lab-left-1.0 lab-right-1.0 lab-shared-1.5
```

Что произошло логически:

1. Допустимы lab-left 1.0 и 2.0.
2. Resolver рассматривает более новую lab-left 2.0.
3. Но lab-right 1.0 требует lab-shared 1.5.
4. lab-left 2.0 требует lab-shared в диапазоне от 2 до 3.
5. Эти ограничения несовместимы.
6. Resolver возвращается к выбору lab-left.
7. Рассматривает lab-left 1.0.
8. Требования теперь совместимы с lab-shared 1.5.

```mermaid
flowchart TD
    A["Выбор lab-left 2.0"] --> B["lab-shared >=2,<3"]
    R["lab-right 1.0"] --> C["lab-shared ==1.5"]
    B --> D["Пересечение пустое"]
    C --> D
    D --> E["Backtracking"]
    E --> F["Выбор lab-left 1.0"]
    F --> G["lab-shared >=1,<2"]
    C --> H["Совместимый кандидат: 1.5"]
    G --> H
    H --> I["Решение найдено"]
```

Не установлено ни одного нового учебного пакета, поскольку указан `--dry-run`.

Проверяем план:

```bash
.venv/bin/python - <<'PY'
import json

with open("plan.json", encoding="utf-8") as f:
    plan = json.load(f)

for item in plan["install"]:
    meta = item["metadata"]
    print(meta["name"], meta["version"], item["requested"])
PY
```

Проверенный набор строк:

```text
lab-right 1.0 True
lab-shared 1.5 False
lab-left 1.0 True
```

Порядок элементов JSON не является порядком установки, который следует использовать как контракт приложения.

---

## 9. ResolutionImpossible — конфликт без допустимого решения

Теперь запретим resolver выбирать lab-left 1.0:

```bash
.venv/bin/python -m pip install \
  --no-index \
  --find-links=wheelhouse \
  --dry-run \
  --ignore-installed \
  "lab-left==2.0" \
  "lab-right==1.0"
```

Результат — ошибка:

```text
ERROR: Cannot install lab-left==2.0 and lab-right==1.0
because these package versions have conflicting dependencies.

The conflict is caused by:
    lab-left 2.0 depends on lab-shared<3 and >=2
    lab-right 1.0 depends on lab-shared==1.5

ERROR: ResolutionImpossible
```

Показан сокращённый фактический вывод.

Математическая причина:

```text
[2, 3) ∩ {1.5} = ∅
```

Ни одна версия не удовлетворяет обоим требованиям.

Что делать в реальном проекте:

1. Выяснить, какие проекты формируют конфликтующие ограничения.
2. Проверить, доступны ли совместимые версии этих проектов.
3. Ослабить собственные ограничения, только если совместимость приложения это допускает.
4. Обновить или заменить несовместимую зависимость.
5. При необходимости разделить приложения по независимым окружениям.

> [!warning]
> Не использовать `--no-deps` как магическое исправление конфликта. Эта опция отключает обработку зависимостей, но не делает несовместимые версии совместимыми.

### Проверка уже нарушенной среды

Отдельное окружение для намеренно неправильной установки:

```bash
python3 -m venv .venv-broken

.venv-broken/bin/python -m pip install \
  --no-index --find-links=wheelhouse lab-left==2.0

.venv-broken/bin/python -m pip install \
  --no-index --find-links=wheelhouse --no-deps lab-right==1.0

.venv-broken/bin/python -m pip check
```

Фактический вывод:

```text
lab-right 1.0 has requirement lab-shared==1.5, but you have lab-shared 2.5.
```

Код завершения `pip check` в эксперименте — 1.

Команда обнаруживает конфликт требований установленной среды. Она не выполняет исправление и не гарантирует, что приложение прошло функциональные тесты.

---

## 10. requirements.txt: набор инструкций для pip

Файл требований содержит требования к установке:

```text
lab-left>=1,<3
lab-right==1.0
```

Можно назвать его `requirements.txt`, `requirements.in` или другим именем. Смысл определяет содержимое и инструмент, а не расширение.

```bash
.venv/bin/python -m pip install -r requirements.in
```

В лаборатории добавляем локальный источник:

```bash
.venv/bin/python -m pip install \
  --no-index --find-links=wheelhouse \
  -r requirements.in
```

Формат pip requirements-файлов допускает больше, чем dependency specifier:

- Пустые строки и комментарии.
- Требования с версиями и markers.
- Включение других requirements-файлов через `-r`.
- Ограничения через `-c`.
- Некоторые параметры источников и установки.
- Хеши файлов.

Например:

```text
# Application dependencies
-c constraints.txt
lab-left>=1,<3
lab-right==1.0
```

Но не каждый requirements.txt содержит полностью зафиксированный граф.

Сравни:

```text
requests>=2.32,<3
```

и:

```text
lab-left==1.0
lab-right==1.0
lab-shared==1.5
```

Первый задаёт политику допустимых версий. Второй фиксирует результаты конкретного учебного разрешения.

---

## 11. Constraints: ограничения без требования установить

Содержимое `constraints.txt`:

```text
lab-shared==1.5
lab-unused==1.0
```

Запрос:

```bash
.venv/bin/python -m pip install \
  --no-index \
  --find-links=wheelhouse \
  --dry-run \
  --ignore-installed \
  -c constraints.txt \
  "lab-left>=1,<3"
```

Проверенный результат:

```text
Would install lab-left-1.0 lab-shared-1.5
```

Почему lab-unused не появился?

- Constraints не создаёт нового требования к установке проекта.
- Оно ограничивает выбор версии, если проект уже понадобился из корневых требований или зависимостей.
- lab-unused нигде не запрошен и не требуется другими проектами.

Почему lab-left выбран версии 1.0?

- Constraint фиксирует lab-shared 1.5.
- lab-left 2.0 требует lab-shared >=2,<3.
- lab-left 1.0 совместим с lab-shared 1.5.

| Requirement | Constraint |
|---|---|
| Просит установить проект при выполнении условий | Ограничивает версию, если проект требуется |
| Создаёт корневое требование | Не создаёт корневое требование |
| `-r requirements.txt` | `-c constraints.txt` |
| Поддерживает extras в обычном требовании | Constraints не предназначены для задания extras |

Constraints удобны для общей политики версий в нескольких окружениях, временного исключения проблемных релизов и согласования ограничений между слоями зависимостей.

---

## 12. pip freeze: снимок, а не resolver

Если выполнить:

```bash
.venv/bin/python -m pip freeze
```

pip выведет сведения об установленных дистрибутивах в формате requirements.

Это удобно для получения снимка существующей среды.

Но `pip freeze`:

- Не решает граф заново.
- Не доказывает отсутствие конфликтов.
- Не отличает автоматически необходимые проекту прямые зависимости от случайно установленных проектов.
- Не фиксирует по умолчанию хеши всех целевых артефактов.
- Не записывает версию самого Python и системные библиотеки.
- Имеет правила исключения bootstrap-пакетов по умолчанию, зависящие от версии Python.

Проверка:

```bash
.venv-broken/bin/python -m pip freeze
.venv-broken/bin/python -m pip check
```

В нашем намеренно нарушенном окружении freeze показывает установленные версии, однако pip check возвращает ошибку.

Следовательно, список установленного состояния не обязательно равен корректному решению исходной задачи.

### pip list и pip inspect

```bash
.venv/bin/python -m pip list
.venv/bin/python -m pip inspect > installed.json
```

- `pip list` — просмотр установленных дистрибутивов.
- `pip inspect` — структурированные метаданные установленной среды.
- `pip freeze` — представление установленного состояния в формате requirements.
- `pip install --dry-run --report plan.json` — план разрешения и установки.

Это разные типы данных.

---

## 13. Что такое lock-файл

Lock-файл описывает выбранный набор зависимостей для воспроизводимой установки.

Разделяем:

### Декларация намерения

```text
lab-left>=1,<3
lab-right==1.0
```

Она отвечает:

> Какие зависимости разрешено использовать?

### Результат разрешения

```text
lab-left==1.0
lab-right==1.0
lab-shared==1.5
```

Он отвечает:

> Какая комбинация конкретных версий выбрана?

### Результат с фиксированными артефактами

```text
lab-left==1.0 --hash=sha256:<digest>
lab-right==1.0 --hash=sha256:<digest>
lab-shared==1.5 --hash=sha256:<digest>
```

Он дополнительно ограничивает допустимые файлы установки. Здесь `<digest>` — обозначение места для реального хеша; это не готовый файл.

### Три уровня воспроизводимости

| Уровень | Что зафиксировано | Чего ещё нет |
|---|---|---|
| Диапазоны | Допустимые версии | Конкретное решение |
| Точные версии | Набор выбранных дистрибутивов | Не обязательно конкретные файлы и целевая среда |
| Версии + хеши и условия совместимости | Допустимые артефакты и контекст | Не обязательно системные библиотеки, ОС и результат сборки из исходников |

Python lock-файл не гарантирует идентичность всей машины:

- Версия интерпретатора может отличаться.
- Платформа и архитектура могут отличаться.
- ОС и внешние shared libraries могут отличаться.
- Сборка из sdist способна зависеть от toolchain и среды.
- Файлы пакетов должны оставаться доступными.
- Необходимые данные и конфигурация приложения могут находиться за пределами lock-файла.

---

## 14. pip-tools: от requirements.in до зафиксированных требований

pip-tools состоит из двух основных CLI-инструментов:

| Инструмент | Роль |
|---|---|
| `pip-compile` | Разрешает входные требования и формирует зафиксированный requirements-файл. |
| `pip-sync` | Приводит установленный набор проектов к требованиям выбранных файлов, с учётом собственных исключений инструмента. |

Используем отдельное инструментальное venv, чтобы зависимости самого pip-tools не загрязняли venv нашего приложения.

### Установка инструмента

```bash
python3 -m venv .venv-tools

.venv-tools/bin/python -m pip install \
  "pip==25.3" "pip-tools==7.5.2"

.venv-tools/bin/pip-compile --version
```

Проверенный вывод:

```text
pip-compile, version 7.5.2
```

Версии здесь закреплены как проверенная совместимая комбинация для лаборатории. Это не требование устанавливать именно эти версии во всех проектах.

### Компиляция requirements.in

У нас уже есть файл:

```text
lab-left>=1,<3
lab-right==1.0
```

Запускаем:

```bash
.venv-tools/bin/pip-compile \
  --no-index \
  --find-links=wheelhouse \
  --generate-hashes \
  --output-file requirements.txt \
  requirements.in
```

Проверяем:

```bash
cat requirements.txt
```

Сокращённое представление результата:

```text
--find-links wheelhouse

lab-left==1.0 \
    --hash=sha256:<хеш wheel lab-left>
    # via -r requirements.in

lab-right==1.0 \
    --hash=sha256:<хеш wheel lab-right>
    # via -r requirements.in

lab-shared==1.5 \
    --hash=sha256:<хеш wheel lab-shared>
    # via
    #   lab-left
    #   lab-right
```

Реальный файл содержит полные 64-символьные SHA-256. Значения в примере заменены описаниями, поскольку повторное формирование ZIP-архива может изменять его байты, включая метаданные времени. Используй сгенерированный на твоей машине requirements.txt.

Зафиксированы:

- Прямые зависимости: lab-left, lab-right.
- Транзитивная зависимость: lab-shared.
- Конкретные версии.
- Хеши допустимых архивов.
- Пояснения о происхождении требований.

### Как установить результат

```bash
.venv/bin/python -m pip install \
  --no-index \
  --find-links=wheelhouse \
  --require-hashes \
  -r requirements.txt

.venv/bin/python -m pip check
.venv/bin/python -m pip freeze
```

Проверено:

```text
No broken requirements found.
lab-left==1.0
lab-right==1.0
lab-shared==1.5
```

Важно: `--require-hashes` проверяет хеши **архивов дистрибутивов**, а не только версию из метаданных.

### RECORD и --hash — разные уровни целостности

| Механизм | Что хешируется |
|---|---|
| wheel / .dist-info/RECORD | Файлы внутри дистрибутива или установленные файлы |
| requirements.txt с --hash | Конкретный файл дистрибутива целиком |
| pylock.toml hashes | Разрешённые артефакты в записи lock-файла |

Хеш архива можно вычислить вручную:

```bash
sha256sum wheelhouse/lab_left-1.0-py3-none-any.whl
```

Он должен соответствовать хешу, сгенерированному pip-compile для этого файла.

Не изменяй wheelhouse после формирования хешированного файла требований. При изменении артефактов пересчитай результат разрешения и проверь изменения.

### Как обновлять зависимости

В реальном проекте типичные команды:

```bash
pip-compile --upgrade requirements.in
pip-compile --upgrade-package requests requirements.in
```

Первая разрешает полный пересмотр закреплённых версий, вторая запрашивает обновление выбранного проекта с выполнением остальных требований.

В нашей локальной лаборатории сохраняй параметры `--no-index --find-links=wheelhouse --generate-hashes` и явный путь к `.venv-tools/bin/pip-compile`.

Если выходной requirements.txt уже существует, pip-compile старается сохранить выбранные совместимые версии, пока не запрошено соответствующее обновление или изменение не требует нового решения.

---

## 15. pip install и pip-sync — установка не равна синхронизации

Предположим, что venv уже содержит зафиксированный набор, но разработчик установил ещё один пакет.

```bash
.venv/bin/python -m pip install \
  --no-index --find-links=wheelhouse \
  lab-unused==1.0
```

Теперь:

```bash
.venv/bin/python -m pip freeze
```

Среди установленных проектов появился lab-unused.

Если снова выполнить `pip install -r requirements.txt`, то сам факт отсутствия lab-unused в requirements.txt не означает его автоматическое удаление.

### Синхронизация целевого окружения

Проверим предполагаемые действия:

```bash
.venv-tools/bin/pip-sync \
  --dry-run \
  --python-executable "$PWD/.venv/bin/python" \
  requirements.txt
```

Проверенный результат:

```text
Would uninstall:
  lab-unused
```

Теперь выполним синхронизацию:

```bash
.venv-tools/bin/pip-sync \
  --python-executable "$PWD/.venv/bin/python" \
  requirements.txt
```

Результат:

```text
Successfully uninstalled lab-unused-1.0
```

Проверка:

```bash
.venv/bin/python -m pip freeze
```

```text
lab-left==1.0
lab-right==1.0
lab-shared==1.5
```

В нашем эксперименте все нужные пакеты уже установлены из локального wheelhouse, поэтому синхронизация только удалила лишний проект.

Если используется новый целевой venv и требуется установка, сначала проверь параметры источников; для строго локальной синхронизации передавай подходящие параметры pip через `--pip-args` и сохраняй доступ к хешированным файлам.

Системные и bootstrap-проекты, которые pip-sync исключает из автоматического управления, не следует считать обычными зависимостями приложения.

> [!warning]
> pip-sync способен удалять установленные проекты. Перед запуском проверяй `--python-executable`, путь целевой среды и план через `--dry-run`. Не направляй синхронизацию в системный Python.

---

## 16. pylock.toml: стандартизированный формат lock-файла

До сих пор использовали зафиксированный requirements.txt, который служит практическим форматом установки.

Но существуют отдельные форматы lock-файлов инструментов и стандартизированный формат `pylock.toml`, описанный в PEP 751.

Ключевое отличие: это структурированный TOML-файл с записями проектов, условиями и сведениями об артефактах.

В проверенном pip 26.3 доступна экспериментальная команда `pip lock`.

Проверь свой pip:

```bash
.venv/bin/python -m pip lock --help
```

Если подкоманда отсутствует, не пытайся применить её к неподдерживаемой версии pip. Продолжай основной сценарий с pip-tools либо отдельно используй проверенную версию pip в учебном окружении.

### Эксперимент 7 — создать настоящий pylock.toml

```bash
.venv/bin/python -m pip lock \
  --no-index \
  --find-links=wheelhouse \
  -o pylock.toml \
  -r requirements.in

cat pylock.toml
```

В проверенной реализации выдано предупреждение, что команда экспериментальна.

Структура результата:

```toml
lock-version = "1.0"
created-by = "pip"

[[packages]]
name = "lab-left"
version = "1.0"

[[packages.wheels]]
name = "lab_left-1.0-py3-none-any.whl"
url = "file:///.../wheelhouse/lab_left-1.0-py3-none-any.whl"

[packages.wheels.hashes]
sha256 = "<реальный хеш>"
```

Показана одна сокращённая запись. В полном файле также находятся lab-right 1.0 и lab-shared 1.5.

В конкретном эксперименте локальные источники записаны как абсолютные file URL. Такой файл нельзя бездумно переносить в директорию с другими путями и ожидать доступа к тем же артефактам.

Спецификация поддерживает более сложное описание сред, маркеров и артефактов. Конкретный набор поддерживаемых инструментом возможностей необходимо проверять по его версии.

### Восстановление среды из pylock.toml

В проверенном pip 26.3 поддерживается экспериментальная установка из этого формата через `-r`:

```bash
python3 -m venv .venv-locked

.venv-locked/bin/python -m pip install \
  --no-index \
  -r pylock.toml

.venv-locked/bin/python -m pip freeze
.venv-locked/bin/python -m pip check
```

Проверенный набор версий:

```text
lab-left==1.0
lab-right==1.0
lab-shared==1.5
```

Документация pip lock указывает, что созданный им lock действителен для текущих Python и платформы. Для другой целевой конфигурации нужна отдельная проверка.

> [!important]
> Стандарт файла и реализация команды установки — разные вопросы. PEP 751 описывает формат pylock.toml. Поддержка создания и использования этого формата в проверенной версии pip обозначена как экспериментальная.

---

## 17. Сравнение всех файлов и инструментов

| Сущность | Кто создаёт | Что описывает | Назначение |
|---|---|---|---|
| `requirements.in` | Разработчик | Прямые требования | Вход для resolver / pip-compile |
| `requirements.txt` | Разработчик или инструмент | Требования, диапазоны либо закреплённые версии | Установка через pip |
| `constraints.txt` | Разработчик или инструмент | Дополнительные ограничения | Управление выбором версий |
| `pip freeze` | pip | Уже установленное состояние | Снимок среды |
| `plan.json` | pip install --report | План конкретного разрешения | Анализ и диагностика |
| `requirements.txt` с hashes | pip-compile и другие инструменты | Закреплённые проекты и допустимые архивы | Проверяемая установка |
| `pylock.toml` | Совместимый locker | Структурированный зафиксированный набор | Воспроизводимая установка |
| `pyproject.toml` | Разработчик и инструменты | Метаданные, требования и настройки проекта | Тема следующей главы |

Здесь одна и та же сущность `requirements.txt` присутствует в разных ролях намеренно: имя файла не определяет степень фиксации.

### Типичный процесс

```mermaid
flowchart TD
    A["Прямые требования проекта"] --> B["Resolver"]
    C["Constraints"] --> B
    D["Индекс и метаданные"] --> B
    E["Python и платформа"] --> B
    B --> F["Зафиксированный набор"]
    F --> G["Установка в чистый venv"]
    G --> H["pip check"]
    H --> I["Тесты приложения"]
```

Ключевая идея: зависимости описываются отдельно от уже созданного окружения. Окружение должно быть воссоздаваемым результатом этого описания.

---

## 18. Диагностика конфликтов и проверка воспроизводимости

Когда установка перестала работать:

1. Определи точную версию Python и pip.
2. Убедись, что работаешь в ожидаемом venv.
3. Найди прямые требования и constraints.
4. Прочитай конфликтующие `Requires-Dist`.
5. Построй план через `--dry-run --report`.
6. Если resolver сообщает конфликт, вычисли пересечение диапазонов.
7. Исправь требования либо выбери совместимую версию.
8. Перекомпилируй фиксированный список.
9. Создай новое окружение и установи из зафиксированных данных.
10. Выполни `pip check` и тесты приложения.

### Практическая структура проекта

```text
project/
├── .gitignore
├── .venv/
├── requirements.in
├── requirements.txt
├── constraints.txt
└── main.py
```

- `.venv/` не хранится в Git.
- Входные требования и зафиксированный результат сохраняются в репозитории.
- Обновления зависимостей выполняются осознанно.
- Воспроизводимость тестируется в новом окружении.

---

## 19. Контрольные задания

- [ ] Создать учебные wheel-файлы и изучить Requires-Dist в METADATA.
- [ ] Предсказать итоговый набор версий при требованиях lab-left>=1,<3 и lab-right==1.0.
- [ ] Проверить backtracking через dry run.
- [ ] Прочитать plan.json и определить прямые и транзитивные зависимости.
- [ ] Вызвать ResolutionImpossible при lab-left==2.0 и lab-right==1.0.
- [ ] Доказать действие constraints без установки lab-unused.
- [ ] Создать намеренно конфликтующую среду и проверить её через pip check.
- [ ] Установить pip-tools в отдельный venv.
- [ ] Скомпилировать requirements.in с хешами.
- [ ] Проверить SHA-256 одного wheel через sha256sum.
- [ ] Установить закреплённый список в venv.
- [ ] Добавить лишний пакет и удалить его через осознанный pip-sync.
- [ ] Создать pylock.toml при наличии поддерживающего pip.
- [ ] Воссоздать среду из зафиксированных данных.
- [ ] Сравнить установленные версии двух независимых окружений.

Контрольные вопросы:

1. Почему фиксация версии одного проекта не фиксирует граф зависимостей?
2. Чем requirement отличается от candidate?
3. Из какого файла pip узнаёт требования дистрибутива?
4. Как markers влияют на граф?
5. Что именно запрашивает extra?
6. Почему `~=1.4` отличается от `~=1.4.2`?
7. Что такое backtracking?
8. Почему resolver возвращает ResolutionImpossible?
9. Что именно ограничивает constraints?
10. Почему freeze не является полноценным resolver?
11. Чем hashes дистрибутивов отличаются от RECORD?
12. Как pip-sync отличается от pip install -r?
13. Почему lock-файл не гарантирует идентичность всей операционной среды?
14. Чем plan.json отличается от pylock.toml?
15. Что должно храниться в Git, а что можно пересоздать?

---

## 20. Следующий этап

Сейчас разработчик вручную хранит требования в отдельном `requirements.in`.

Но настоящему Python-проекту нужны и другие метаданные:

- Имя и версия.
- Требования к Python.
- Runtime-зависимости.
- Optional dependencies.
- Entry points.
- Система сборки.
- Настройки инструментов.

Для этого применяется `pyproject.toml`.

**Следующая глава: [[05_Pyproject_TOML|pyproject.toml — метаданные проекта, PEP 517/518/621, dependencies, optional-dependencies и настройки инструментов]].**

---

## Официальные спецификации и документация

- [Version specifiers — PEP 440](https://packaging.python.org/en/latest/specifications/version-specifiers/)
- [Dependency specifiers — PEP 508](https://packaging.python.org/en/latest/specifications/dependency-specifiers/)
- [pip — dependency resolution](https://pip.pypa.io/en/stable/topics/dependency-resolution/)
- [pip — requirements file format](https://pip.pypa.io/en/stable/reference/requirements-file-format/)
- [pip — constraints files](https://pip.pypa.io/en/stable/user_guide/#constraints-files)
- [pip — installation report](https://pip.pypa.io/en/stable/reference/installation-report/)
- [pip freeze](https://pip.pypa.io/en/stable/cli/pip_freeze/)
- [pip check](https://pip.pypa.io/en/stable/cli/pip_check/)
- [pip-tools](https://pip-tools.readthedocs.io/en/stable/)
- [pylock.toml specification — PEP 751](https://packaging.python.org/en/latest/specifications/pylock-toml/)
- [pip lock](https://pip.pypa.io/en/stable/cli/pip_lock/)
