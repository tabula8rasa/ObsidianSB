---
title: "03 — Виртуальные окружения Python: устройство venv"
tags:
  - python
  - python-engineering
  - venv
  - virtual-environments
aliases:
  - Virtual environments
  - Python venv
---

# 03 — Виртуальные окружения Python

[[00_Python_Engineering_Roadmap|Карта курса]] · [[02_Pip_PyPI_and_Distributions|Предыдущая глава: pip и дистрибутивы]] · [[04_Dependency_Resolution_and_Locks|Следующая глава: зависимости и воспроизводимость]]

> [!abstract] Главный вопрос
> Как два Python-приложения могут использовать один базовый интерпретатор, но иметь разные установленные версии одной и той же библиотеки?

Основные эксперименты проверены на Linux, CPython 3.12.16, pip 26.3. Особенности CPython 3.14 отмечены отдельно.

---

## 1. Проблема общей среды

На предыдущем этапе мы установили дистрибутив в отдельную папку:

```bash
python3 -m pip install --target=target idna==3.10
PYTHONPATH="$PWD/target" python3 -c 'import idna'
```

Этот эксперимент доказал два важных факта:

- Установка дистрибутива — размещение файлов и метаданных.
- Импорт работает, если Python находит эти файлы через механизм поиска модулей.

Но управлять отдельными директориями и вручную задавать `PYTHONPATH` для каждого проекта неудобно.

Представим два проекта:

```text
project-a/
└── main.py          # Нужен idna 3.10

project-b/
└── main.py          # Нужен idna 3.11
```

Если оба проекта используют одну и ту же папку установки сторонних библиотек, возникает конфликт:

```mermaid
flowchart TD
    A["Project A: idna 3.10"] --> C["Общий site-packages"]
    B["Project B: idna 3.11"] --> C
    C --> D["Одна активная установка idna"]
```

Стандартный `pip install` предназначен для управления установкой проекта в конкретном окружении. Он не создаёт автоматически для каждого приложения независимый набор версий.

Решение:

```mermaid
flowchart TD
    P["Базовая установка CPython"] --> A["Окружение A"]
    P --> B["Окружение B"]
    A --> C["A/site-packages/idna 3.10"]
    B --> D["B/site-packages/idna 3.11"]
```

**Виртуальное окружение — отдельное Python-окружение, созданное поверх базовой установки интерпретатора, со своим префиксом и отдельными путями установки библиотек.**

---

## 2. Что venv создаёт и чего не создаёт

| Сущность | Создаётся при стандартном `python -m venv .venv` |
|---|---|
| Директория окружения | Да |
| `pyvenv.cfg` | Да |
| Собственные директории установки библиотек | Да |
| Ссылка или копия исполняемого файла Python | Да |
| Скрипты активации | Да |
| pip | Да, если доступен стандартный bootstrap и не указан `--without-pip` |
| Полная отдельная установка стандартной библиотеки | Нет |
| Новая версия Python, скачанная из интернета | Нет |
| Виртуальная машина | Нет |
| Контейнер | Нет |
| Независимая файловая система или сеть | Нет |

`venv` обеспечивает отдельное окружение установки зависимостей, а не защитный барьер операционной системы.

Если программа из venv имеет доступ к файлам вне окружения, она может читать их. Если обычному процессу пользователя разрешён сетевой доступ, venv сам по себе его не ограничивает.

---

## 3. Создаём лабораторную работу

```bash
mkdir -p ~/python-engineering/03-venv
cd ~/python-engineering/03-venv

python3 --version
command -v python3

python3 -m venv .venv-a
python3 -m venv .venv-b
```

Созданы два независимых окружения на основе выбранной установки `python3`.

Здесь важно не перепутать:

- `.venv-a` и `.venv-b` — имена директорий.
- Название `.venv` — распространённое соглашение, а не специальное обязательное имя.
- В Linux ведущая точка делает директорию скрытой для некоторых стандартных режимов отображения.

### Что такое venv сам по себе

`venv` — модуль стандартной библиотеки Python, реализованный на Python.

```bash
python3 - <<'PY'
import venv
import inspect

print("venv:", venv.__file__)
print("EnvBuilder:", venv.EnvBuilder)
print(inspect.signature(venv.EnvBuilder))
PY
```

Когда выполняем:

```bash
python3 -m venv .venv-a
```

происходит знакомый по главе 01 механизм запуска пакета через `-m`. CPython выполняет CLI-код модуля venv, который вызывает операции создания окружения.

Исследуй исходную реализацию:

```bash
python3 - <<'PY'
import inspect
import venv

print(inspect.getsource(venv.EnvBuilder.create))
PY
```

Точное содержание функции зависит от версии Python. В ней можно обнаружить операции подготовки директорий, конфигурации, исполняемого файла, pip и скриптов.

Схема создания:

```mermaid
flowchart TD
    A["python3 -m venv .venv-a"] --> B["CLI модуля venv"]
    B --> C["EnvBuilder"]
    C --> D["Создать структуру директорий"]
    D --> E["Записать pyvenv.cfg"]
    E --> F["Установить ссылки или копии Python"]
    F --> G["Подготовить pip через ensurepip"]
    G --> H["Создать скрипты активации"]
```

Это концептуальная схема стандартного успешного создания окружения. В зависимости от параметров и версии CPython отдельные операции меняются или пропускаются.

---

## 4. Физическое устройство venv

### Эксперимент 1 — исследование файлов

```bash
ls -la .venv-a
ls -la .venv-a/bin
find .venv-a -maxdepth 3 -type d | sort
cat .venv-a/pyvenv.cfg
```

Структура CPython 3.12 на Linux:

```text
.venv-a/
├── pyvenv.cfg
├── bin/
│   ├── python
│   ├── python3
│   ├── python3.12
│   ├── pip
│   ├── pip3
│   ├── pip3.12
│   ├── activate
│   ├── activate.fish
│   ├── activate.csh
│   └── Activate.ps1
├── include/
└── lib/
    └── python3.12/
        └── site-packages/
            ├── pip/
            └── pip-26.3.dist-info/
```

К этой структуре могут добавляться другие файлы, созданные системой и инструментами. Точное дерево на твоей машине покажут команды.

| Элемент | Что содержит |
|---|---|
| `pyvenv.cfg` | Метаданные конфигурации виртуального окружения. |
| `bin/python*` | Ссылки или исполняемые файлы Python. |
| `bin/pip*` | CLI-скрипты установленного pip. |
| `bin/activate*` | Скрипты настройки оболочки. |
| `lib/python3.X/site-packages/` | Установленные сторонние пакеты и `.dist-info`. |
| `include/` | Директорию, связанную с заголовками и установкой компонентов. |

На Windows структура отличается: исполняемые файлы и скрипты находятся в `Scripts`, а установленные библиотеки — в `Lib/site-packages`. Все последующие команды рассчитаны на Linux.

### Самое важное наблюдение

Стандартный venv, созданный в нашей Linux-лаборатории, не содержит полноценной копии стандартной библиотеки.

Проверим:

```bash
.venv-a/bin/python - <<'PY'
import json
import sysconfig

print("json:", json.__file__)
print("stdlib:", sysconfig.get_path("stdlib"))
print("purelib:", sysconfig.get_path("purelib"))
PY
```

Концептуальный вывод:

```text
json: /.../base-python/lib/python3.12/json/__init__.py
stdlib: /.../base-python/lib/python3.12
purelib: /.../03-venv/.venv-a/lib/python3.12/site-packages
```

Вывод доказывает разделение:

- Стандартная библиотека берётся из базовой установки.
- Сторонние дистрибутивы устанавливаются внутрь окружения.

---

## 5. Интерпретатор внутри venv: ссылка или копия

### Эксперимент 2 — проверить физические исполняемые файлы

```bash
ls -l .venv-a/bin/python*
readlink .venv-a/bin/python
readlink -f .venv-a/bin/python
readlink -f "$(command -v python3)"
file -L .venv-a/bin/python
```

В проверенной установке CPython 3.12.16:

```text
python -> python3
python3 -> /.../base-python/bin/python3
python3.12 -> python3
```

Итоговые пути после разрешения символических ссылок совпадают с базовым исполняемым файлом.

Не следует делать из этого вывод, что каждый venv на любой платформе обязательно использует ссылки. Выбор зависит от платформы, параметров и реализации.

Проверим запуск двух процессов:

```bash
python3 - <<'PY'
import os
import sys

print("sys.executable:", sys.executable)
print("sys.prefix:", sys.prefix)
print("/proc/self/exe:", os.readlink("/proc/self/exe"))
PY

.venv-a/bin/python - <<'PY'
import os
import sys

print("sys.executable:", sys.executable)
print("sys.prefix:", sys.prefix)
print("/proc/self/exe:", os.readlink("/proc/self/exe"))
PY
```

`/proc/self/exe` — Linux-механизм доступа к исполняемому файлу текущего процесса. В нашем эксперименте с символическими ссылками получены следующие отношения:

| Атрибут | Базовый Python | Python из venv |
|---|---|---|
| `sys.executable` | `/…/base-python/bin/python3` | `/…/.venv-a/bin/python` |
| `/proc/self/exe` | Базовый бинарный файл | Тот же базовый бинарный файл |
| `sys.prefix` | Базовый префикс | Директория `.venv-a` |

> [!important]
> Здесь один физический бинарный файл CPython исполняется в разных процессах с разной конфигурацией окружения.

### Что делает `--copies`

Можно попросить venv использовать копии исполняемых файлов вместо символических ссылок:

```bash
python3 -m venv --without-pip --copies .venv-copy

ls -l .venv-copy/bin/python*
file .venv-copy/bin/python
```

В проверенной Linux-среде в `.venv-copy/bin` созданы обычные исполняемые файлы, а не ссылки.

При этом даже копирование бинарного файла не означает копирования всей установки Python. `pyvenv.cfg` по-прежнему содержит ссылку на базовую конфигурацию, а стандартная библиотека берётся из базовой установки.

> [!note]
> Создание venv с другой версией Python требует сначала иметь эту версию интерпретатора. Сам `venv` не устанавливает произвольные версии Python.

---

## 6. Как CPython понимает, что запущен из venv

Это центральный механизм главы.

### Эксперимент 3 — pyvenv.cfg

```bash
cat .venv-a/pyvenv.cfg
```

Фактическая структура на CPython 3.12.16 с сокращёнными путями:

```ini
home = /.../base-python/bin
include-system-site-packages = false
version = 3.12.16
executable = /.../base-python/bin/python3.12
command = /.../base-python/bin/python3 -m venv /.../03-venv/.venv-a
```

| Ключ | Назначение |
|---|---|
| `home` | Расположение базового исполняемого файла, используемое при поиске базовой установки. |
| `include-system-site-packages` | Разрешено ли добавлять системные пути сторонних пакетов к путям окружения. |
| `version` | Версия Python, использованная при создании окружения. |
| `executable` | Сведения о базовом исполняемом файле в проверенной версии venv. |
| `command` | Команда создания окружения, записанная модулем venv. |

Набор служебных ключей зависит от версии Python. Главными для описываемой модели являются путь к базовой установке и политика подключения системных сторонних пакетов.

### Зачем этот файл нужен

Представь, что `.venv-a/bin/python` является символической ссылкой на базовый Python.

Если бы при определении окружения интерпретатор учитывал только разрешённый путь физического бинарного файла, он не смог бы отличить `.venv-a` от `.venv-b`.

Поэтому при вычислении путей CPython учитывает расположение запущенного исполняемого файла и ищет `pyvenv.cfg` рядом с ним либо на уровень выше, с предусмотренным для venv поведением относительно символических ссылок.

```mermaid
flowchart TD
    A[".venv-a/bin/python"] --> B["ОС запускает CPython"]
    B --> C["Определение путей интерпретатора"]
    C --> D["Обнаружение .venv-a/pyvenv.cfg"]
    D --> E["home: найти базовую установку"]
    D --> F["Префикс окружения: .venv-a"]
    E --> G["Базовый stdlib и base_prefix"]
    F --> H["Пути установки и site-packages venv"]
    G --> I["sys.path"]
    H --> I
```

Это логическая схема нормального запуска без специальных переопределений, например `PYTHONHOME`, и с обычной обработкой `site`.

---

## 7. Пара sys.prefix и sys.base_prefix

### Эксперимент 4 — сравнение конфигураций

Создай файл `inspect_env.py`:

```python
import os
import sys
import sysconfig
import site
import json

print("executable:", sys.executable)
print("prefix:", sys.prefix)
print("base_prefix:", sys.base_prefix)
print("exec_prefix:", sys.exec_prefix)
print("base_exec_prefix:", sys.base_exec_prefix)
print("virtual environment:", sys.prefix != sys.base_prefix)
print("default scheme:", sysconfig.get_default_scheme())
print("stdlib:", sysconfig.get_path("stdlib"))
print("purelib:", sysconfig.get_path("purelib"))
print("platlib:", sysconfig.get_path("platlib"))
print("scripts:", sysconfig.get_path("scripts"))
print("user site enabled:", site.ENABLE_USER_SITE)
print("VIRTUAL_ENV:", os.environ.get("VIRTUAL_ENV"))
print("json source:", json.__file__)
print("sys.path:")
print(*sys.path, sep="\n")
```

Теперь выполни без активации:

```bash
python3 inspect_env.py

.venv-a/bin/python inspect_env.py

.venv-b/bin/python inspect_env.py
```

Сравни:

| Атрибут | Базовое окружение | Окружение A | Окружение B |
|---|---|---|---|
| `sys.prefix` | Базовый префикс | `.venv-a` | `.venv-b` |
| `sys.base_prefix` | Базовый префикс | Базовый префикс | Базовый префикс |
| `sys.exec_prefix` | Базовый exec-префикс | `.venv-a` | `.venv-b` |
| `sys.base_exec_prefix` | Базовый exec-префикс | Базовый exec-префикс | Базовый exec-префикс |
| `virtual environment` | False | True | True |
| `purelib` | Базовый site-packages | site-packages A | site-packages B |

В основной конфигурации CPython на Linux `prefix` и `exec_prefix` могут совпадать, но предназначены для разных категорий пути: `exec_prefix` связан с платформозависимыми компонентами установки.

Ключевая проверка:

```python
sys.prefix != sys.base_prefix
```

Для стандартного запуска из venv это показывает, что действующий префикс отличается от префикса базовой установки.

### Как связано с sysconfig

`sysconfig` использует действующую конфигурацию Python для вычисления схемы и адресов установки.

```bash
.venv-a/bin/python - <<'PY'
import sysconfig

print(sysconfig.get_default_scheme())
for k, v in sysconfig.get_paths().items():
    print(k, v)
PY
```

Обрати внимание:

- Путь `stdlib` ведёт к базовой установке.
- `purelib` и `platlib` в нашем эксперименте ведут к site-packages окружения.
- `scripts` ведёт к `.venv-a/bin`.

Именно поэтому pip, запущенный этим Python, устанавливает обычные сторонние дистрибутивы внутрь данного venv без ручного параметра `--target`.

---

## 8. Важное различие между Python 3.12 и 3.14

На уровне CPython создание путей поиска и обработка модуля `site` — отдельные стадии.

### Эксперимент 5 — флаг -S

```bash
.venv-a/bin/python -c 'import sys; print(sys.prefix); print(sys.base_prefix); print(sys.path)'

.venv-a/bin/python -S -c 'import sys; print(sys.prefix); print(sys.base_prefix); print(sys.path)'
```

В проверенном CPython 3.12.16 обычный запуск дал:

```text
/.../03-venv/.venv-a
/.../base-python
```

Запуск с `-S` дал:

```text
/.../base-python
/.../base-python
```

При этом site-packages окружения отсутствовал в `sys.path` второго процесса.

Почему изменился `sys.prefix`?

- В CPython 3.12 установка префикса виртуального окружения завершалась при обработке `site`.
- Флаг `-S` запрещает автоматический импорт и обычную инициализацию `site`.
- Начиная с CPython 3.14, установка `sys.prefix` и `sys.exec_prefix` в соответствии с `pyvenv.cfg` перенесена в раннюю инициализацию путей.
- Поэтому в Python 3.14 и последующих версиях `-S` уже не сбрасывает префикс venv к базовому префиксу. Он по-прежнему отключает обычные изменения путей, выполняемые `site`.

| Поведение при обычном запуске из venv | CPython 3.12 |
|---|---|
| `sys.prefix` | Префикс venv |
| `sys.base_prefix` | Базовый префикс |
| При `-S`: `sys.prefix` | Базовый префикс |

| Поведение | CPython 3.14 |
|---|---|
| `sys.prefix` | Префикс venv |
| `sys.base_prefix` | Базовый префикс |
| При `-S`: `sys.prefix` | Префикс venv |

> [!note] Проверка знания
> Если увидишь объяснение venv, которое утверждает, что `sys.prefix` всегда устанавливается модулем `site`, проверь версию документации. Для 3.14 это описание устарело.

---

## 9. Откуда в новом venv появляется pip

При создании venv команда не обязана обращаться к PyPI.

CPython содержит механизм bootstrap pip через модуль стандартной библиотеки `ensurepip`.

### Эксперимент 6 — создать venv без pip

```bash
python3 -m venv --without-pip .venv-bare

.venv-bare/bin/python -m pip --version
```

Ожидаемый результат в новом изолированном окружении CPython:

```text
/.../.venv-bare/bin/python: No module named pip
```

Интерпретатор работает:

```bash
.venv-bare/bin/python --version
.venv-bare/bin/python -c 'print("works")'
```

Значит, pip не является необходимым компонентом выполнения Python-кода.

Исследуем `ensurepip`:

```bash
.venv-bare/bin/python -m ensurepip --version

python3 - <<'PY'
import ensurepip
from pathlib import Path

print("ensurepip:", ensurepip.__file__)
print("bundled pip:", ensurepip.version())

bundle = Path(ensurepip.__file__).parent / "_bundled"

if bundle.exists():
    print(*bundle.glob("*.whl"), sep="\n")
PY
```

В проверенной сборке:

```text
pip 26.3
/.../lib/python3.12/ensurepip/_bundled/pip-26.3-py3-none-any.whl
```

Расположение wheel — деталь конкретной сборки CPython. Некоторые поставщики Python изменяют комплектацию.

### Ручной bootstrap pip

```bash
.venv-bare/bin/python -m ensurepip --upgrade

.venv-bare/bin/python -m pip --version
```

Проверенный сокращённый вывод:

```text
Successfully installed pip-26.3
pip 26.3 from /.../.venv-bare/lib/python3.12/site-packages/pip (python 3.12)
```

Теперь в venv появились файлы pip и его установленные метаданные.

```mermaid
flowchart TD
    A["Базовый Python"] --> B["venv без установленных библиотек"]
    C["Компоненты ensurepip"] --> D["Bootstrap"]
    B --> D
    D --> E[".venv-bare/site-packages/pip"]
    D --> F[".venv-bare/bin/pip3"]
```

`ensurepip` использует доступные локальные компоненты. Этот bootstrap не требует скачивания pip из интернета.

Отличие от `pip install --upgrade pip`:

- `ensurepip --upgrade` устанавливает или обновляет pip на основе доступного локального комплекта.
- `pip install --upgrade pip` обращается к настроенным источникам пакетов и разрешает обновление pip.
- `venv --upgrade-deps` обновляет базовые зависимости окружения через pip и может требовать доступа к индексам.

Наличие `ensurepip` зависит от способа поставки Python. Если модуль отсутствует, следует использовать документацию своего дистрибутива Linux, а не устанавливать pip в системный Python случайными командами.

---

## 10. Главный эксперимент: два окружения, две версии библиотеки

До этого мы только изучали конфигурацию.

Теперь докажем изоляцию установок.

Сначала скачиваем два wheel одной библиотеки. Фиксируем версии для эксперимента:

```bash
mkdir -p wheels

python3 -m pip download --no-deps --only-binary=:all: \
  --dest wheels idna==3.10

python3 -m pip download --no-deps --only-binary=:all: \
  --dest wheels idna==3.11

ls -lh wheels
```

Теперь используем pip каждого venv без активации и без обращения к индексу:

```bash
.venv-a/bin/python -m pip install \
  --no-index --find-links=wheels --no-deps idna==3.10

.venv-b/bin/python -m pip install \
  --no-index --find-links=wheels --no-deps idna==3.11
```

idna выбран для лаборатории, поскольку его базовые установки этих версий не требуют обязательных runtime-зависимостей.

### Проверяем физические файлы

```bash
find .venv-a/lib -type d -name 'idna*'
find .venv-b/lib -type d -name 'idna*'
```

Результат:

```text
.venv-a/lib/python3.12/site-packages/idna
.venv-a/lib/python3.12/site-packages/idna-3.10.dist-info

.venv-b/lib/python3.12/site-packages/idna
.venv-b/lib/python3.12/site-packages/idna-3.11.dist-info
```

### Проверяем фактический импорт

```bash
.venv-a/bin/python -c 'import sys,idna; print(sys.prefix, idna.__version__, idna.__file__, sep="\n")'

.venv-b/bin/python -c 'import sys,idna; print(sys.prefix, idna.__version__, idna.__file__, sep="\n")'
```

Проверенный на практике результат:

```text
/.../03-venv/.venv-a
3.10
/.../03-venv/.venv-a/lib/python3.12/site-packages/idna/__init__.py

/.../03-venv/.venv-b
3.11
/.../03-venv/.venv-b/lib/python3.12/site-packages/idna/__init__.py
```

Проверим метаданные:

```bash
.venv-a/bin/python -m pip list
.venv-b/bin/python -m pip list
```

Окружение A содержит idna 3.10, окружение B — idna 3.11.

### Что происходит внутри

```mermaid
flowchart TD
    A[".venv-a/bin/python"] --> C["sys.prefix = .venv-a"]
    B[".venv-b/bin/python"] --> D["sys.prefix = .venv-b"]
    C --> E["sys.path включает site-packages A"]
    D --> F["sys.path включает site-packages B"]
    E --> G["import idna: версия 3.10"]
    F --> H["import idna: версия 3.11"]
```

Ещё раз важное отличие:

- `sys.modules` — кеш модулей внутри каждого процесса.
- `site-packages` — набор файлов, хранящийся на диске в окружении.

Процессы всегда имеют независимые пространства Python-объектов. venv дополнительно организует независимые места установки дистрибутивов.

---

## 11. Что на самом деле делает активация

Команда:

```bash
source .venv-a/bin/activate
```

не запускает Python, не копирует интерпретатор и не создаёт новую виртуальную машину.

Она исполняет shell-скрипт в текущей оболочке.

### Эксперимент 7 — сравнить состояние shell

Проводим эксперимент в новой Bash-оболочке либо после деактивации других окружений:

```bash
command -v python3
echo "$PATH"
echo "${VIRTUAL_ENV-<unset>}"

source .venv-a/bin/activate

command -v python
command -v python3
command -v pip
echo "$PATH"
echo "$VIRTUAL_ENV"

python -c 'import sys, idna; print(sys.prefix); print(idna.__version__)'
```

Результат после активации:

```text
/.../03-venv/.venv-a/bin/python
/.../03-venv/.venv-a/bin/python3
/.../03-venv/.venv-a/bin/pip

/.../03-venv/.venv-a/bin:...другие записи PATH...

/.../03-venv/.venv-a

/.../03-venv/.venv-a
3.10
```

В проверенном скрипте Bash-активации:

1. Запоминается старое значение PATH.
2. В начало PATH добавляется `.venv-a/bin`.
3. Устанавливается переменная `VIRTUAL_ENV`.
4. При стандартной настройке изменяется приглашение оболочки.
5. При наличии временно удаляется `PYTHONHOME` с возможностью восстановления.
6. Определяется shell-функция `deactivate`.

Скрипт можно прочитать целиком:

```bash
cat .venv-a/bin/activate
```

Ключевое изменение:

```text
До:
PATH=/usr/local/bin:/usr/bin:...

После:
PATH=/.../.venv-a/bin:/usr/local/bin:/usr/bin:...
```

Теперь shell первым находит `.venv-a/bin/python`. А уже CPython обнаруживает `pyvenv.cfg` и загружает конфигурацию окружения.

```mermaid
flowchart TD
    A["source .venv-a/bin/activate"] --> B["Изменение PATH оболочки"]
    B --> C["Команда python"]
    C --> D["Shell находит .venv-a/bin/python"]
    D --> E["CPython определяет venv по конфигурации"]
    E --> F["Свой sys.prefix и site-packages"]
```

### Почему source, а не bash activate

```bash
source .venv-a/bin/activate
```

выполняет команды скрипта в текущей оболочке, поэтому изменения переменных сохраняются в ней.

Если выполнить:

```bash
bash .venv-a/bin/activate
```

создастся дочерняя оболочка. Её изменения окружения не будут перенесены автоматически в родительскую оболочку после завершения.

Проверь:

```bash
deactivate
before="$PATH"

bash .venv-a/bin/activate

if [ "$PATH" = "$before" ]; then
    echo "Parent PATH unchanged"
fi
```

### Деактивация

```bash
source .venv-a/bin/activate
type deactivate
deactivate

echo "${VIRTUAL_ENV-<unset>}"
command -v python3
```

`deactivate` — shell-функция, подготовленная скриптом активации. Она восстанавливает изменённые значения, включая PATH.

Деактивация:

- Не удаляет директорию venv.
- Не удаляет библиотеки.
- Не завершает уже запущенные Python-процессы.
- Не влияет автоматически на другие оболочки.
- Восстанавливает состояние той оболочки, где была выполнена активация.

---

## 12. Активация не обязательна

Весь эксперимент с двумя версиями idna мы уже выполнили без активации.

```bash
.venv-a/bin/python -c 'import sys,idna; print(sys.prefix, idna.__version__)'
```

Результат:

```text
/.../.venv-a 3.10
```

Python определил окружение, хотя мы не выполняли `source`.

### VIRTUAL_ENV не определяет принадлежность процесса

Проверим:

```bash
.venv-a/bin/python - <<'PY'
import os
import sys

print("VIRTUAL_ENV:", os.environ.get("VIRTUAL_ENV"))
print("is venv:", sys.prefix != sys.base_prefix)
PY
```

В неактивированной оболочке получим:

```text
VIRTUAL_ENV: None
is venv: True
```

Обратный эксперимент — передать переменную VIRTUAL_ENV базовому Python, когда shell не активирован:

```bash
BASE_PYTHON="$(command -v python3)"

VIRTUAL_ENV="$PWD/.venv-a" "$BASE_PYTHON" - <<'PY'
import os
import sys

print("VIRTUAL_ENV:", os.environ["VIRTUAL_ENV"])
print("is venv:", sys.prefix != sys.base_prefix)
PY
```

Если `BASE_PYTHON` действительно указывает на базовую установку, то:

```text
VIRTUAL_ENV: /.../.venv-a
is venv: False
```

Объяснение:

- VIRTUAL_ENV служит для shell и внешних инструментов.
- Само наличие этой переменной не направляет CPython в указанное окружение.
- Интерпретатор устанавливает конфигурацию на основе способа запуска и своих правил вычисления путей.

### Рекомендация для автоматизации

В shell интерактивная активация удобна:

```bash
source .venv-a/bin/activate
python main.py
```

Для автоматизированных сценариев можно вообще не активировать:

```bash
.venv-a/bin/python main.py
.venv-a/bin/python -m pip list
```

В обоих случаях выбираем один и тот же интерпретатор окружения.

---

## 13. Почему pip из venv устанавливает именно в этот venv

Исследуем CLI-скрипт из окружения:

```bash
head -n 1 .venv-a/bin/pip
head -n 1 .venv-b/bin/pip
```

В проверенном Linux-окружении:

```text
#!/.../.venv-a/bin/python3
#!/.../.venv-b/bin/python3
```

Это shebang — указание интерпретатора, с которым ОС запускает скрипт.

При вызове:

```bash
.venv-a/bin/pip list
```

скрипт запускается соответствующим Python благодаря shebang.

При вызове:

```bash
.venv-a/bin/python -m pip list
```

мы напрямую задаём интерпретатор, а затем запускаем его пакет pip.

Проверяем:

```bash
.venv-a/bin/pip --version
.venv-a/bin/python -m pip --version

.venv-b/bin/pip --version
.venv-b/bin/python -m pip --version
```

Почему абсолютный путь имеет значение?

- Он определяет, какой интерпретатор запустится.
- Соответствующий `pyvenv.cfg` определяет окружение.
- `sysconfig` предоставляет адреса установки.
- pip размещает дистрибутивы по соответствующей схеме.

Отдельная копия pip сама по себе не является механизмом изоляции. Изоляция основана на конфигурации интерпретатора и путях установки.

> [!note]
> Для длинных путей или специальных случаев CLI-генератор может создавать обёртку с иным shebang/пусковым механизмом. Поэтому исследуем реальные файлы своей установки.

---

## 14. Границы изоляции

### 14.1. Стандартная библиотека остаётся общей

```bash
.venv-a/bin/python -c 'import json; print(json.__file__)'
.venv-b/bin/python -c 'import json; print(json.__file__)'
```

Обе команды в нашей лаборатории показали один файл из базовой стандартной библиотеки.

Для стандартного venv это ожидаемо. Изоляция сторонних установок не требует дублировать весь stdlib.

### 14.2. Системные сторонние пакеты можно разрешить

```bash
python3 -m venv --without-pip --system-site-packages .venv-shared

cat .venv-shared/pyvenv.cfg

.venv-shared/bin/python - <<'PY'
import sys
import site

print(*sys.path, sep="\n")
print("user site enabled:", site.ENABLE_USER_SITE)
PY
```

В конфигурации:

```ini
include-system-site-packages = true
```

В проверенной среде после путей самого venv в `sys.path` появился путь базового стороннего site-packages.

| Обычное venv | `--system-site-packages` |
|---|---|
| Отдельный site-packages | Отдельный site-packages |
| Базовый stdlib доступен | Базовый stdlib доступен |
| Базовые сторонние библиотеки не подключаются стандартным `site` | Базовые сторонние библиотеки подключаются |
| User site отключён стандартной конфигурацией venv | User site определяется настройками и режимом запуска |

Для проектов, требующих воспроизводимых независимых наборов зависимостей, используем стандартный новый venv без `--system-site-packages`.

### 14.3. PYTHONPATH способен нарушить изоляцию

Эксперимент специально демонстрирует неправильную конфигурацию.

```bash
B_SITE="$(
    .venv-b/bin/python -c 'import sysconfig; print(sysconfig.get_path("purelib"))'
)"

PYTHONPATH="$B_SITE" .venv-a/bin/python - <<'PY'
import sys
import idna

print("prefix:", sys.prefix)
print("idna:", idna.__version__)
print("file:", idna.__file__)
print(*sys.path, sep="\n")
PY
```

Проверенный результат:

```text
prefix: /.../.venv-a
idna: 3.11
file: /.../.venv-b/lib/python3.12/site-packages/idna/__init__.py
```

Мы запустили Python из окружения A, но принудительно добавили site-packages окружения B раньше обычных путей поиска и импортировали пакет B.

Теперь запустим с `-E`, чтобы CPython игнорировал переменные окружения Python:

```bash
PYTHONPATH="$B_SITE" .venv-a/bin/python -E -c 'import idna; print(idna.__version__, idna.__file__)'
```

Проверенный вывод:

```text
3.10 /.../.venv-a/lib/python3.12/site-packages/idna/__init__.py
```

`-E` предназначен для игнорирования переменных среды `PYTHON*`; он не превращает интерпретатор в безопасную песочницу.

Также `sys.path` могут изменить код программы, настройки `site`, `.pth`-файлы и механизмы импорта.

### 14.4. venv не защищает от конфликтов имён

Если в директории запуска лежит собственный файл с именем `idna.py`, то при стандартных условиях поиска он может быть найден раньше установленного пакета.

Поэтому при ошибках импорта проверяем:

```bash
.venv-a/bin/python -c 'import sys, idna; print(idna.__file__); print(*sys.path, sep="\n")'
```

Не делаем вывод о том, какой пакет импортирован, только по выводу `pip list`.

### 14.5. venv не управляет системными зависимостями

Если пакет использует внешнюю динамическую библиотеку ОС, venv не устанавливает её автоматически как системный пакет.

Он также не изолирует:

- Права пользователя.
- Сетевые подключения.
- Переменные окружения приложения.
- Файлы ОС.
- Все внешние shared libraries.

---

## 15. Почему venv не нужно переносить или хранить в Git

Рассмотрим два физических факта:

- `pyvenv.cfg` содержит путь к базовому Python.
- CLI-скрипты внутри venv в типичном POSIX-сценарии привязаны к пути интерпретатора окружения.

Проверим:

```bash
grep '^home' .venv-a/pyvenv.cfg
head -n 1 .venv-a/bin/pip
readlink -f .venv-a/bin/python
```

Если перенести директорию на другую машину, абсолютные пути и платформенные компоненты могут стать недействительными.

Поэтому venv рассматривается как **воссоздаваемый результат установки**, а не как исходный код проекта.

Структура проекта:

```text
my_project/
├── .gitignore
├── .venv/
├── main.py
├── requirements.txt
└── README.md
```

Пользовательский `.gitignore`:

```gitignore
.venv/
__pycache__/
*.pyc
```

Начиная с Python 3.13 модуль venv по умолчанию создаёт файл игнорирования Git внутри окружения. Для CPython 3.12 можно явно добавить директорию окружения в `.gitignore` проекта.

### Пересоздание вместо копирования

Базовый сценарий:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

Но этот сценарий корректен только тогда, когда requirements.txt описывает нужные зависимости с достаточной точностью.

Именно этот вопрос разберём в главе 04.

---

## 16. Параметры venv

Посмотри доступные параметры своей версии Python:

```bash
python3 -m venv --help
```

| Параметр | Назначение |
|---|---|
| `--without-pip` | Не выполнять bootstrap pip при создании. |
| `--system-site-packages` | Разрешить использование базовых сторонних пакетов. |
| `--symlinks` | Запросить использование символических ссылок вместо копий там, где это поддерживается. |
| `--copies` | Запросить копирование исполняемых файлов вместо ссылок. |
| `--prompt NAME` | Настроить обозначение окружения в приглашении shell. |
| `--upgrade` | Обновить окружение при сценарии обновления базового Python на месте. |
| `--upgrade-deps` | Обновить базовые зависимости venv через pip. |
| `--clear` | Очистить существующую целевую директорию перед созданием окружения. |

> [!warning]
> `--clear` изменяет содержимое существующей директории. Используй его только после проверки, что целевой путь действительно содержит предназначенное для пересоздания виртуальное окружение.

### Что насчёт virtualenv, uv и Poetry?

- `venv` — встроенный модуль Python.
- `virtualenv` — отдельный инструмент создания виртуальных окружений.
- `uv` и Poetry могут создавать окружения и управлять ими как часть проектного workflow.
- Эти инструменты мы будем изучать после базовых механизмов pip, venv, метаданных и разрешения зависимостей.

---

## 17. Диагностика: почему импортируется не тот пакет

Если пакет установлен, но не импортируется или имеет неправильную версию, проверяем цепочку сверху вниз.

### Шаг 1. Какой Python выбран shell?

```bash
command -v python
command -v python3
command -v pip
```

### Шаг 2. Какая конфигурация активного процесса?

```bash
python -c 'import sys; print(sys.executable); print(sys.prefix); print(sys.base_prefix)'
```

### Шаг 3. К какому Python относится pip?

```bash
python -m pip --version
```

### Шаг 4. Что установлено?

```bash
python -m pip show idna
```

### Шаг 5. Какой модуль реально найден?

```bash
python -c 'import importlib.util; print(importlib.util.find_spec("idna"))'
python -c 'import idna; print(idna.__file__); print(idna.__version__)'
```

### Шаг 6. Не изменены ли пути?

```bash
printf '%s\n' "${PYTHONPATH-<unset>}"
printf '%s\n' "${PYTHONHOME-<unset>}"
python -c 'import sys; print(*sys.path, sep="\n")'
```

```mermaid
flowchart TD
    A["Пакет установлен, но импорт неверен"] --> B["Проверить shell PATH"]
    B --> C["Проверить sys.executable"]
    C --> D["Проверить sys.prefix и base_prefix"]
    D --> E["Проверить python -m pip"]
    E --> F["Проверить sys.path"]
    F --> G["Установить origin через find_spec"]
    G --> H["Сравнить с реальным module.__file__"]
```

---

## 18. Контрольные задания

### Лабораторная работа

- [ ] Создать два venv из одной базовой установки Python.
- [ ] Исследовать `pyvenv.cfg`.
- [ ] Проверить символические ссылки в `bin`.
- [ ] Сравнить физический бинарный файл через `/proc/self/exe`.
- [ ] Найти базовую стандартную библиотеку.
- [ ] Сравнить `sys.prefix` и `sys.base_prefix`.
- [ ] Сравнить схемы установки `sysconfig`.
- [ ] Создать venv без pip и выполнить bootstrap через ensurepip.
- [ ] Установить idna 3.10 в первое окружение, idna 3.11 — во второе.
- [ ] Подтвердить версии и пути импортируемых файлов.
- [ ] Сравнить PATH до и после активации.
- [ ] Запустить каждый venv без активации.
- [ ] Доказать, что VIRTUAL_ENV не является механизмом определения venv.
- [ ] Создать окружение с `--system-site-packages`.
- [ ] Добавить site-packages второго venv через PYTHONPATH и обнаружить нарушение изоляции.
- [ ] Сравнить поведение обычного запуска и `-S` с учётом своей версии Python.

### Контрольные вопросы

1. Какую проблему устраняет venv?
2. Что физически находится внутри его директории?
3. Должен ли venv содержать полную копию стандартной библиотеки?
4. Как один бинарный файл может использовать разные Python-окружения?
5. Какую роль играет `pyvenv.cfg`?
6. Чем отличаются `sys.prefix` и `sys.base_prefix`?
7. Почему pip устанавливает зависимости внутрь выбранного venv?
8. Откуда берётся pip в новой директории окружения?
9. Что делает `source .venv/bin/activate`?
10. Зачем нужен `deactivate`?
11. Можно ли запустить Python из venv без активации?
12. Почему нельзя считать VIRTUAL_ENV достаточным доказательством запуска из venv?
13. Почему `PYTHONPATH` способен изменить результат импорта?
14. Что меняет `--system-site-packages`?
15. Почему venv нельзя считать контейнером или защитной песочницей?
16. Что изменилось в обработке префиксов CPython 3.14?
17. Почему venv следует пересоздавать, а не переносить между машинами?

---

## 19. Переход к следующей главе: воспроизводимость

Мы умеем создавать отдельные среды.

Но теперь появляется новая задача:

```text
Developer A:
.venv-a/
├── requests V1
├── urllib3 U1
└── idna I1

Developer B:
.venv-b/
├── requests V2
├── urllib3 U2
└── idna I2
```

Оба разработчика могли выполнить одинаковую команду:

```bash
python -m pip install requests
```

Но в разные моменты времени или на разных версиях Python набор выбранных дистрибутивов может различаться.

Нужно уметь описать:

- Прямые зависимости.
- Транзитивные зависимости.
- Ограничения допустимых версий.
- Выбранные версии конкретного разрешения.
- Граф требований и конфликты.
- Воспроизводимый набор артефактов для установки.

**Следующий этап: [[04_Dependency_Resolution_and_Locks|Dependency resolution, requirements.txt, constraints, lock-файлы и pip-tools]].**

---

## Официальная документация

- [venv — Python 3.12](https://docs.python.org/3.12/library/venv.html)
- [venv — Python 3.13](https://docs.python.org/3.13/library/venv.html)
- [PEP 405 — Python Virtual Environments](https://peps.python.org/pep-0405/)
- [ensurepip — bootstrap pip](https://docs.python.org/3.12/library/ensurepip.html)
- [Инициализация sys.path — Python 3.14](https://docs.python.org/3.14/library/sys_path_init.html)
- [site — настройка путей поиска](https://docs.python.org/3.14/library/site.html)
- [sysconfig — схемы установки](https://docs.python.org/3/library/sysconfig.html)
