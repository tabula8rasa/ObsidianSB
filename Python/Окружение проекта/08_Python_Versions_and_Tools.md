---
title: "08. Версии Python и изолированные CLI-утилиты"
aliases:
  - Python version management
  - pyenv, uv python, pipx, uvx
tags:
  - python
  - python-engineering
  - pyenv
  - uv
  - pipx
  - packaging
stage: 8
---

# 08. Версии Python и изолированные CLI-утилиты

> [!abstract] Место в курсе
> - Карта курса: [[00_Python_Engineering_Roadmap]]
> - Предыдущий этап: [[07_Uv_Poetry_and_Project_Managers]]
> - Следующий этап: доставка Python-проектов (этап 09).
>
> Мы уже умеем устанавливать зависимости, создавать виртуальные окружения, описывать проект и собирать wheel. Теперь разберём два вопроса, которые предшествуют и следуют за созданием окружения: **откуда берётся сам интерпретатор** и **как доставить CLI-приложение в отдельное окружение, не превращая его в зависимость каждого проекта**.

# Часть I. От команды в терминале до конкретного Python

## 1. Три независимых уровня

Не смешиваем три объекта:

| Уровень | Что управляется | Инструменты |
|---|---|---|
| Установка Python | Интерпретатор, стандартная библиотека, поддерживающие файлы | системный пакетный менеджер, pyenv, uv python |
| Окружение проекта | Сторонние библиотеки для данного проекта | venv, uv sync, Poetry |
| Окружение утилиты | Приложение и его собственные зависимости | pipx, uv tool, uvx |

Один Python обслуживает несколько venv. Один компьютер содержит несколько установок Python. CLI-утилита также запускается на конкретном Python, но не обязана использовать Python проекта.

```mermaid
flowchart TD
    OS["Операционная система"]
    V1["CPython 3.11"]
    V2["CPython 3.12"]
    V3["CPython 3.13"]
    E1["project-a/.venv"]
    E2["project-b/.venv"]
    E3["pipx: course-probe"]
    E4["uvx: временный venv"]
    OS --> V1
    OS --> V2
    OS --> V3
    V2 --> E1
    V2 --> E2
    V1 --> E3
    V3 --> E4
```

> [!important] Главная мысль
> pyenv и uv python управляют базовыми установками. venv создаёт окружения на основе этих установок. pipx и uv tool управляют окружениями отдельных программ. Они решают разные задачи, даже если один инструмент способен выполнять несколько ролей.

### 1.1. Что мы называем установкой Python?

Пример структуры Linux-установки CPython:

```text
prefix/
├── bin/
│   ├── python3
│   ├── python3.12
│   └── pip3.12
├── lib/
│   └── python3.12/
│       ├── os.py
│       ├── pathlib.py
│       ├── importlib/
│       ├── encodings/
│       ├── lib-dynload/
│       └── site-packages/
├── include/
│   └── python3.12/
└── share/
```

Это концептуальная структура, а не обещание одинаковой раскладки для всех дистрибутивов. В частности, pip не является обязательной частью каждой установки.

- `bin/python3.12` — исполняемый файл интерпретатора или ссылка на него.
- `lib/python3.12` — стандартная библиотека и вспомогательные модули.
- `lib-dynload` — расширения, скомпилированные в нативный код.
- `include/python3.12` — заголовочные файлы для разработки расширений.
- `site-packages` — одно из мест для сторонних установленных пакетов.

При выполнении `python script.py` запускается уже существующая установка Python. Python не устанавливается заново на каждый вызов.

### 1.2. Версия, реализация и сборка

```bash
python3 -VV
python3 -c 'import sys, platform; print(sys.version_info); print(sys.implementation.name); print(platform.machine())'
```

Пример:

```text
Python 3.12.16 ...
sys.version_info(major=3, minor=12, micro=16, releaselevel='final', serial=0)
cpython
x86_64
```

| Обозначение | Значение |
|---|---|
| 3 | major |
| 12 | minor |
| 16 | micro/patch |
| CPython | реализация языка |
| x86_64 | архитектура |
| Linux/glibc | часть платформенных условий исполнения |

CPython и PyPy реализуют Python, но имеют разное внутреннее устройство. Два CPython одной версии также могут быть собраны с различными опциями, компиляторами и системными библиотеками.

## 2. Как оболочка находит Python

Когда в Bash вводим:

```bash
python -V
```

сначала оболочка определяет, что означает имя `python`: alias, функция, builtin или внешний исполняемый файл. Для внешнего файла она использует PATH и свой кеш поиска команд.

```bash
type -a python python3 pip pip3
command -v python3
printf '%s\n' "$PATH" | tr ':' '\n'
```

Пример PATH:

```text
/home/me/.local/bin
/usr/local/bin
/usr/bin
```

Если в первых двух каталогах нет `python3`, оболочка найдёт `/usr/bin/python3`. Если мы добавим в начало PATH другую папку с исполняемым файлом этого имени, результат изменится.

```mermaid
flowchart LR
    C["python -V"] --> S["Shell: alias/function/builtin"]
    S --> P["Поиск внешнего файла в PATH"]
    P --> E["python executable"]
    E --> R["Запуск CPython"]
```

Команды диагностики:

```bash
type -a python3
command -v python3
ls -l "$(command -v python3)"
readlink -f "$(command -v python3)"
file -L "$(command -v python3)"
```

Последние три применяем, когда `command -v` вернул путь, а не имя функции или alias. `readlink -f` — вариант для Linux.

| Команда | Что показывает |
|---|---|
| type -a | Все видимые определения команды |
| command -v | Что выберет текущая оболочка |
| readlink -f | Конечный путь после разрешения символических ссылок |
| file -L | Тип конечного файла |
| hash -r | Очищает кеш найденных команд Bash |

> [!note] PATH не равен sys.path
> PATH определяет поиск исполняемых команд оболочкой. sys.path определяет поиск Python-модулей внутри уже запущенного процесса. Изменение sys.path не переключает установленную версию Python.

### 2.1. Мини-эксперимент: порядок PATH без установки дополнительных программ

```bash
(
  LAB="$(mktemp -d)"
  mkdir -p "$LAB/a" "$LAB/b"

  printf '#!/bin/sh\necho executable-A\n' > "$LAB/a/demo-path"
  printf '#!/bin/sh\necho executable-B\n' > "$LAB/b/demo-path"
  chmod +x "$LAB/a/demo-path" "$LAB/b/demo-path"

  PATH="$LAB/a:$LAB/b:$PATH"
  demo-path
  PATH="$LAB/b:$LAB/a:$PATH"
  hash -r
  demo-path

  rm -r -- "$LAB"
)
```

Ожидаемый вывод:

```text
executable-A
executable-B
```

Скобки создают подоболочку: после завершения исходный PATH родительского терминала не меняется.

Именно этот принцип используется при активации venv, при настройке pyenv и при публикации команд pipx.

## 3. Как узнать, на каком Python исполняется код

Создадим диагностический скрипт:

```python
# inspect_python.py
import os
import platform
import site
import sys
import sysconfig

print("version:", sys.version.split()[0])
print("implementation:", sys.implementation.name)
print("executable:", sys.executable)
print("real executable:", os.path.realpath(sys.executable))
print("prefix:", sys.prefix)
print("base_prefix:", sys.base_prefix)
print("in venv:", sys.prefix != sys.base_prefix)
print("platform:", platform.platform())
print("stdlib:", sysconfig.get_path("stdlib"))
print("purelib:", sysconfig.get_path("purelib"))
print("platlib:", sysconfig.get_path("platlib"))
print("SOABI:", sysconfig.get_config_var("SOABI"))
print("site-packages:", site.getsitepackages())
```

```bash
python3 inspect_python.py
```

### 3.1. Что показывают эти поля

- `sys.executable` — путь к Python, которым запущен процесс.
- `sys.prefix` — префикс активной установки или виртуального окружения.
- `sys.base_prefix` — префикс базовой установки, если запускаемся в стандартном venv.
- `stdlib` — каталог стандартной библиотеки.
- `purelib` — каталог установки чистых Python-модулей.
- `platlib` — каталог установки платформенных компонентов Python-пакетов.
- `SOABI` — идентификатор ABI расширений, используемый в данной конфигурации.
- `sys.prefix != sys.base_prefix` — стандартная проверка нахождения внутри venv, а не универсальная проверка всех способов изоляции.

Вывод `real executable` и `sys.executable` способен различаться: оболочка и Python сохраняют сведения о пути запуска, а ОС при исполнении следует по ссылке.

## 4. Почему две версии Python не используют одно окружение

На Linux CPython 3.11 и 3.13 могут показывать:

```text
cpython-311-x86_64-linux-gnu
cpython-313-x86_64-linux-gnu
```

Это разные ABI. Нативное расширение с именем вида:

```text
example.cpython-311-x86_64-linux-gnu.so
```

не следует переносить из site-packages Python 3.11 в каталог Python 3.13.

Wheel также содержит теги совместимости:

```text
course_probe-0.1.0-py3-none-any.whl
example-1.0-cp311-cp311-manylinux_2_17_x86_64.whl
example-1.0-cp311-abi3-manylinux_2_17_x86_64.whl
```

| Тег | Смысл |
|---|---|
| py3-none-any | Чистый Python, нет отдельного ABI и платформенного тега |
| cp311-cp311 | CPython 3.11, его ABI |
| cp311-abi3 | Стабильный ABI CPython с указанной минимальной границей; совместимость требует соблюдения условий остальных тегов |

Даже `py3-none-any` не означает совместимость со всеми Python 3: учитываются `Requires-Python` и фактический код.

### 4.1. Посмотреть совместимые теги на своей машине

Если pip установлен в выбранном Python:

```bash
python -m pip debug --verbose
```

В разделе `Compatible tags` перечисляются сочетания, принимаемые установщиком. Для другого Python запускаем эту же команду его интерпретатором.

Различаются не только бинарные расширения. Зависимости могут иметь маркеры:

```toml
[project]
dependencies = [
    "tomli>=2; python_version < '3.11'",
]
```

На 3.10 потребуется tomli, на 3.11 и выше — нет. Стандартный модуль tomllib доступен с Python 3.11.

> [!important] Следствие
> При смене minor-версии Python проектное окружение создаётся заново из декларации зависимостей и совместимого lock-файла. Копирование старого site-packages не является корректной миграцией.

## 5. Четыре разных ограничения версии

```toml
[project]
requires-python = ">=3.11,<3.14"
```

```text
# .python-version
3.12
```

```text
# путь запуска
.venv/bin/python
```

| Объект | Что выражает |
|---|---|
| requires-python | Диапазон версий, на которых проект объявляет поддержку |
| .python-version | Выбранную версию для локальной работы средствами, читающими этот файл |
| Фактический executable | Какой Python реально запущен |
| Lock-файл | Разрешённые зависимости и условия их установки |

Проверка совместимости — ещё не установка. Pin — ещё не переключение уже запущенного процесса или пересоздание venv.

`3.12` — запрос ветки; `3.12.16` — запрос конкретного patch-релиза. Для pyenv короткий префикс в командах установки/выбора обрабатывается по собственным правилам; для переносимого pin между инструментами используй точную числовую версию, доступную обоим менеджерам.

# Часть II. pyenv — выбор версии через shims

## 6. Какую проблему решает pyenv

Пусть системный пакетный менеджер установил Python 3.13, а нам надо изучать поведение CPython 3.11 и 3.12. Нельзя менять ссылку `/usr/bin/python3` ради проекта: её используют системные программы.

pyenv хранит независимые установки в пользовательском каталоге и выбирает подходящую по контексту.

```text
~/.pyenv/
├── bin/
│   └── pyenv
├── shims/
│   ├── python
│   ├── python3
│   └── pip
├── versions/
│   ├── 3.11.X/
│   │   ├── bin/
│   │   └── lib/
│   └── 3.12.Y/
│       ├── bin/
│       └── lib/
├── plugins/
└── version
```

- `versions/` — реальные установки Python, созданные под управлением pyenv.
- `shims/` — программы-посредники.
- `version` — глобальный выбор pyenv для пользователя.
- `plugins/` — расширения и дополнительные команды; python-build — механизм установки.

pyenv не выполняет роль pip. Сам по себе pyenv не решает зависимости проекта и не создаёт проектный lock-файл.

## 7. Установка pyenv в Linux

> [!warning] Системные изменения
> Не выполняй команды установки, если pyenv уже работает. Ниже отдельная процедура для Arch Linux/Bash. Не меняем системный Python и не отключаем проверку TLS.

Проверка:

```bash
command -v pyenv
pyenv --version
```

На Arch проверь наличие пакета в настроенных репозиториях:

```bash
pacman -Ss '^pyenv$'
```

Либо используй официальный репозиторий pyenv в домашнем каталоге при отсутствии существующей установки:

```bash
git clone https://github.com/pyenv/pyenv.git ~/.pyenv
```

Если каталог уже существует, не клонируй поверх него. Сначала проверь его происхождение и состояние.

Для Bash настройка из официального руководства pyenv:

```bash
export PYENV_ROOT="$HOME/.pyenv"
[[ -d "$PYENV_ROOT/bin" ]] && export PATH="$PYENV_ROOT/bin:$PATH"
eval "$(pyenv init - bash)"
```

Сначала выполни это в терминале и проверь результат. Для постоянного использования добавь один комплект строк в нужный startup-файл Bash (для интерактивного non-login Bash — `~/.bashrc`; для login-оболочки проверь `~/.bash_profile`/профиль и его вызов .bashrc). Для zsh используется соответствующая инициализация.

```bash
pyenv root
pyenv versions
type -a python
```

Источники установки и перечень зависимостей: официальные [README](https://github.com/pyenv/pyenv) и [Suggested build environment](https://github.com/pyenv/pyenv/wiki#suggested-build-environment).

## 8. Как pyenv устанавливает CPython

В стандартном сценарии python-build собирает CPython из исходников:

```mermaid
flowchart TD
    A["pyenv install VERSION"] --> B["python-build: описание версии"]
    B --> C["Загрузка исходников"]
    C --> D["Распаковка и configure"]
    D --> E["Компилятор + make"]
    E --> F["Установка в PYENV_ROOT/versions/VERSION"]
    F --> G["pyenv rehash: обновление shims"]
```

Для успешной сборки нужны компилятор, make, заголовки и подходящие системные библиотеки. При отсутствии системных зависимостей сборка некоторых необязательных модулей завершается ошибкой; успешная установка интерпретатора сама по себе не доказывает наличие этих модулей.

На Arch проверяй рекомендуемый комплект в wiki pyenv; типичные компоненты — base-devel, zlib, OpenSSL, xz, sqlite, readline, libffi, bzip2, ncurses, tk. Названия и набор пакетов привязаны к дистрибутиву и версии CPython.

### 8.1. Выбор версий для лаборатории

```bash
pyenv install --list
pyenv install --list | grep -E '^  3\.11\.[0-9]+$' | tail -5
pyenv install --list | grep -E '^  3\.12\.[0-9]+$' | tail -5
```

В учебном примере:

```bash
pyenv install 3.11
pyenv install 3.12
pyenv versions
```

pyenv разрешает неполные версии в поддерживаемых командах, в том числе install. Для повторения конкретного эксперимента выбери полные версии из вывода `pyenv install --list` и укажи их явно.

Если версия уже установлена, не переустанавливай её без причины.

Проверка модулей после сборки:

```bash
PYENV_VERSION=3.12 pyenv exec python -c 'import ssl, sqlite3, bz2, lzma, ctypes; print(ssl.OPENSSL_VERSION); print(sqlite3.sqlite_version)'
```

Здесь короткая 3.12 привязана к установленной версии средствами pyenv. Для строгой фиксации замени её полным именем из `pyenv versions`. В графическом проекте дополнительно проверяй `import tkinter`.

## 9. Что такое shim

В обычном режиме PATH начинается с каталога:

```text
~/.pyenv/shims
```

Когда команда называется python:

```mermaid
flowchart LR
    A["Shell: python -V"] --> B["~/.pyenv/shims/python"]
    B --> C["pyenv: выбрать версию"]
    C --> D["~/.pyenv/versions/3.12.Y/bin/python"]
    D --> E["CPython"]
```

Shim не является ещё одним интерпретатором Python и не является venv. Это исполняемый посредник, передающий команду механизму выбора pyenv.

```bash
command -v python
pyenv which python
pyenv version
pyenv version-name
```

Ожидаемая форма результата:

```text
/home/me/.pyenv/shims/python
/home/me/.pyenv/versions/3.12.Y/bin/python
3.12.Y (set by /home/me/project/.python-version)
3.12.Y
```

Здесь Y — позиция для выбранного patch-релиза, а не часть команды.

Инспекция:

```bash
head -n 30 "$(pyenv root)/shims/python"
ls -l "$(pyenv which python)"
```

После добавления новых команд, установленных в Python pyenv, можно обновить shims:

```bash
pyenv rehash
```

pyenv создаёт посредников для доступных исполняемых имён в управляемых версиях. Если команда отсутствует среди выбранных версий, выбор может продолжиться по другим доступным версиям из списка и далее по PATH согласно правилам pyenv.

## 10. Приоритет выбора версии pyenv

| Приоритет | Источник |
|---:|---|
| 1 | Переменная PYENV_VERSION |
| 2 | .python-version в рабочем каталоге |
| 3 | Ближайший .python-version в родительских каталогах |
| 4 | Файл $(pyenv root)/version |
| 5 | system при отсутствии другого выбора |

`system` означает Python, найденный дальше по PATH без каталога shims. Это не обязательно именно /usr/bin/python3.

### 10.1. Global

```bash
pyenv global 3.12
pyenv global
cat "$(pyenv root)/version"
```

Это изменение пользовательской настройки pyenv, не всей операционной системы. Если раньше была другая глобальная настройка, запиши её и восстанови после эксперимента. В примере ниже мы изменяем только локальную версию.

### 10.2. Local и наследование по каталогам

```bash
mkdir -p ~/pyenv-lab-08/app/child
cd ~/pyenv-lab-08/app
pyenv local 3.11
cat .python-version
python --version
cd child
pyenv version
python --version
```

Ожидаемый результат: Python 3.11 из выбранного patch-релиза в app и в child. В child нет собственного .python-version; pyenv находит родительский.

```bash
pyenv local 3.12
python --version
pyenv local --unset
python --version
```

После удаления локального pin в child снова применяется pin родителя app.

### 10.3. Shell и временный override

```bash
pyenv shell 3.12
echo "$PYENV_VERSION"
python --version
pyenv shell --unset
python --version
```

`pyenv shell` устанавливает переменную в текущей оболочке при корректной shell-интеграции.

Для единственной команды:

```bash
PYENV_VERSION=3.12 pyenv exec python --version
```

В этих примерах разрешение коротких версий выполняет pyenv; при нескольких patch-релизах уточни полную версию.

## 11. Как pyenv сочетается с venv

```bash
cd ~/pyenv-lab-08/app
pyenv local 3.11
python -m venv .venv
.venv/bin/python --version
cat .venv/pyvenv.cfg
source .venv/bin/activate
command -v python
python -c 'import sys; print(sys.executable); print(sys.prefix); print(sys.base_prefix)'
deactivate
```

При активации .venv/bin становится первым каталогом PATH. Поэтому её Python выбирается раньше shim.

```text
До активации:
  ~/.pyenv/shims/python
После:
  ~/pyenv-lab-08/app/.venv/bin/python
```

Теперь:

```bash
pyenv local 3.12
python --version
.venv/bin/python --version
```

При корректном PATH и отсутствии активного venv первый вызов использует 3.12, второй — исходное окружение на 3.11.

### 11.1. Почему удаление базового Python ломает venv

Виртуальное окружение содержит `pyvenv.cfg` и копию или ссылку на интерпретатор, но опирается на базовую установку, в том числе на её стандартную библиотеку.

Если базовая установка удалена, ссылка и другие пути могут перестать работать. Даже при создании venv с копией бинарника это не становится полностью автономной установкой.

Перед `pyenv uninstall` проверь, нет ли проектов и утилит, использующих этот Python. Не удаляй версию 3.11 в этом упражнении: к ней привязан созданный venv.

### 11.2. Что pyenv не делает

- Не меняет уже запущенный Python-процесс.
- Не решает граф Python-зависимостей.
- Не пересоздаёт проектные venv при смене .python-version.
- Не является гарантией одинакового ABI на разных ОС.

# Часть III. uv python — установка и обнаружение интерпретаторов

## 12. Чем uv отличается от pyenv

Для управляемого CPython uv использует готовые дистрибутивы Python из проекта [python-build-standalone](https://github.com/astral-sh/python-build-standalone). Системный компилятор для такой установки на поддерживаемой платформе не требуется.

```mermaid
flowchart TD
    A["uv python install 3.11"] --> B["Выбор подходящей сборки"]
    B --> C["Загрузка архива"]
    C --> D["Распаковка управляемого Python"]
    D --> E["Доступен uv venv / uv run / uv tool"]
```

pyenv в типовом сценарии соберёт CPython из исходников. uv установит готовую сборку. Результат обоих — отдельный базовый Python, а не окружение проекта.

### 12.1. Терминология uv

- **Managed Python** — установка, которой управляет uv.
- **System Python** в классификации uv — установка вне управления uv, включая Python, установленные pyenv или системным пакетным менеджером.

Не путай эту классификацию с флагом `uv python find --system`, который исключает venv из поиска, но не запрещает uv-managed Python.

## 13. Инвентаризация Python

```bash
uv --version
uv python list
uv python list --only-installed
uv python find
uv python find 3.12
uv python dir
uv python dir --bin
```

| Команда | Назначение |
|---|---|
| uv python list | Доступные для установки и уже установленные версии |
| uv python list --only-installed | Только установленные |
| uv python find 3.12 | Найти подходящий интерпретатор |
| uv python dir | Каталог управляемых установок |
| uv python dir --bin | Каталог публикуемых исполняемых имён |

На проверочной Linux-машине uv 0.13.15 обнаружил CPython 3.12.16 и 3.13.5 до установки дополнительной версии.

```bash
uv python list --only-installed --managed-python
uv python find --managed-python 3.11
uv python find --no-managed-python 3.12
```

- `--managed-python` ограничивает выбор управляемыми uv установками.
- `--no-managed-python` исключает управляемые uv установки.
- `--no-python-downloads` запрещает автоматическое скачивание отсутствующего Python.
- `--system` у find исключает поиск виртуальных окружений.

Если подходящего интерпретатора нет, команда завершится ошибкой поиска. Это средство диагностики, а не способ обещать наличие версии.

## 14. Лаборатория uv: установка и pin без изменений системного PATH

> [!example] Подготовка
> Требуется Linux, Bash и установленный uv. Для этой и следующих частей создай отдельный интерактивный Bash (`bash`), чтобы пользовательские переменные остались в нём. Не используй sudo. При первом скачивании Python и пакетов нужен доступ к официальным источникам.

```bash
LAB="$(mktemp -d)"
export LAB
export UV_PYTHON_INSTALL_DIR="$LAB/python"
export UV_PYTHON_BIN_DIR="$LAB/python-bin"
export UV_CACHE_DIR="$LAB/cache"
export UV_TOOL_DIR="$LAB/tools"
export UV_TOOL_BIN_DIR="$LAB/tool-bin"

cd "$LAB"
uv python install 3.11 --no-bin
uv python install 3.12 --no-bin
uv python install 3.13 --no-bin
uv python list --only-installed
```

`--no-bin` запрещает публикацию имени Python в каталоге исполняемых файлов при установке. uv по-прежнему знает, где установлены версии.

В проверке отдельно скачан Python 3.11.18; 3.12.16 и 3.13.5 уже были установлены, поэтому мы использовали их и не скачивали повторно. Команды выше создают три управляемые установки именно в лаборатории; свободное место и время загрузки учитывай при запуске.

```bash
uv python find --managed-python 3.11
uv python dir
ls -la "$UV_PYTHON_INSTALL_DIR"
```

Фактический журнал установки в проверке:

```text
Downloading cpython-3.11.18-linux-x86_64-gnu (download)
Downloaded cpython-3.11.18-linux-x86_64-gnu (download)
Installed Python 3.11.18
 + cpython-3.11.18-linux-x86_64-gnu
```

Номер patch-релиза зависит от выбранного запроса и каталога сборок конкретного uv; не воспринимай 3.11.18 как обязательный ответ на другой машине.

### 14.1. Что лежит на диске

```bash
UV311="$(uv python find --managed-python 3.11)"
"$UV311" --version
"$UV311" -c 'import sys; print(sys.executable); print(sys.prefix)'
ls -l "$UV311"
ls -la "$(uv python dir)"
```

В проверке uv создал именованный каталог сборки и путь с именем minor-ветки, использовавшийся при выборе Python. Смотри фактические ссылки через ls -l; структура внутреннего хранилища является деталью реализации.

### 14.2. Публикация команды Python

При обычном `uv python install 3.12` актуальные версии uv публикуют имя вида `python3.12` в каталоге, который показывает `uv python dir --bin`. Это не механизм выбора pyenv shims.

Для добавления этого каталога в PATH uv предоставляет `uv python update-shell`. В лаборатории мы не запускаем её: используем абсолютные пути и переменные.

`uv python install --default` также предназначен для публикации имён python и python3; статус и поведение этой опции зависят от версии uv, см. `uv python install --help`. Не заменяй системные ссылки вручную.

## 15. uv python pin и реальные версии

В пределах лаборатории:

```bash
mkdir -p "$LAB/pin-demo"
cd "$LAB/pin-demo"

cat > pyproject.toml <<'TOML'
[project]
name = "pin-demo"
version = "0.1.0"
requires-python = ">=3.11,<3.14"
dependencies = []
TOML

uv python pin 3.12
cat .python-version
uv sync
uv run python --version
cat .venv/pyvenv.cfg
```

`.python-version` содержит:

```text
3.12
```

В проверке uv создал .venv на 3.12.16 и uv.lock.

Теперь меняем только pin:

```bash
uv python pin 3.13
cat .python-version
.venv/bin/python --version
```

Фактический результат:

```text
3.13
Python 3.12.16
```

Вывод принципиален: файл изменился, но старый venv всё ещё содержит Python 3.12.

```bash
uv sync
uv run python --version
cat .venv/pyvenv.cfg
```

В проверке uv 0.13.15 вывел:

```text
Using CPython 3.13.5 interpreter at: /usr/bin/python3.13
Removed virtual environment at: .venv
Creating virtual environment at: .venv
...
Python 3.13.5
```

То есть переход произошёл во время sync; uv пересоздал несовместимое с запросом окружение. Файлы, внесённые вручную внутрь старого venv, не сохраняются. Не размещай в venv исходный код или пользовательские данные.

Повторим:

```bash
uv python pin 3.11
uv sync
uv run python --version
```

В проверке:

```text
Python 3.11.18
```

### 15.1. Граница requires-python

Если проект заявляет:

```toml
requires-python = ">=3.12,<3.14"
```

Python 3.11 не удовлетворяет требованиям. При выборе интерпретатора uv учитывает заявленный диапазон проекта. Не расширяй requires-python только ради устранения ошибки: сначала проверяй, что проект действительно работает на новых версиях.

### 15.2. Поиск и предпочтения uv

uv ищет уже существующие подходящие интерпретаторы, учитывает explicitly requested Python, активные/обнаруженные окружения (в зависимости от команды), проектную конфигурацию и управляемые/неуправляемые установки.

Настройка предпочтений:

```toml
[tool.uv]
python-preference = "managed"
```

Значения: managed, only-managed, system, only-system. Предпочтение — это не pin: оно определяет приоритет источника, а не конкретный номер Python.

`uv python pin --global` устанавливает пользовательский pin uv; `pyenv global` изменяет свой глобальный выбор. Это разные механизмы.

## 16. Один проект, несколько интерпретаторов

```bash
cd "$LAB/pin-demo"
uv venv --python 3.11 "$LAB/venv311"
uv venv --python 3.13 "$LAB/venv313"

"$LAB/venv311/bin/python" -c 'import sys, sysconfig; print(sys.version.split()[0], sys.base_prefix, sysconfig.get_config_var("SOABI"))'
"$LAB/venv313/bin/python" -c 'import sys, sysconfig; print(sys.version.split()[0], sys.base_prefix, sysconfig.get_config_var("SOABI"))'
```

В проверке:

```text
3.11.18 ... cpython-311-x86_64-linux-gnu
3.13.5 ... cpython-313-x86_64-linux-gnu
```

Можно запускать эти два Python одновременно, не активируя никакого окружения. Это основа тестирования библиотеки на нескольких версиях.

```bash
cat "$LAB/venv311/pyvenv.cfg"
ls -l "$LAB/venv311/bin/python"*
```

Смотри `home` и ссылки на базовую установку. После удаления базового Python они останутся существовать как пути, но исполняемый файл, на который они указывают, потеряется.

### 16.1. Обновление и удаление управляемой версии

```bash
uv python install --help
uv python uninstall --help
uv python list --only-installed
```

Для установки точного patch-релиза — `uv python install 3.12.16`, если эта сборка доступна для твоей платформы и версии uv. Для обновления в uv 0.13.15 доступны `uv python upgrade` и `uv python install --upgrade`; проверь help и конкретную версию UV перед запуском.

Не удаляй используемую базовую установку без предварительной миграции связанных окружений. Не переносим вручную каталоги Python и не рассчитываем, что все venv автоматически узнают новый путь.

## 17. pyenv или uv python

| Критерий | pyenv | uv python |
|---|---|---|
| Способ типовой установки CPython | Сборка из исходников | Готовый дистрибутив |
| Выбор в обычной оболочке | Shims + правила версии | Версионные исполняемые имена; выбор внутри команд uv |
| .python-version | Да | Да |
| Пользовательский глобальный выбор | pyenv global | uv python pin --global (в uv) |
| Интегрированное создание venv | Нужны дополнительные команды/плагины | uv venv |
| Разрешение проектных зависимостей | Нет | uv project |
| Нужен собственный compiler toolchain для CPython | При сборке из исходников | Нет для готовых поддерживаемых сборок |
| Особые варианты сборки | Управление через python-build | Доступные готовые сборки и выбор варианта |
| Основная сфера | Управление интерпретаторами в shell | Управление Python и жизненным циклом проекта |

Для проектов на uv начни с uv python. Если нужен контроль configure/CFLAGS, отдельная сборка CPython или shims во всех директориях — изучай pyenv.

# Часть IV. Почему CLI-утилиту следует отделять от проекта

## 18. CLI-приложение — это пакет плюс точка входа

Из этапа 06: запись в pyproject.toml

```toml
[project.scripts]
probe-env = "course_probe:main"
```

при сборке является метаданными. Wheel содержит запись:

```ini
[console_scripts]
probe-env = course_probe:main
```

Установщик при установке создаёт исполняемую команду в bin/ (Scripts/ на Windows). Поэтому имя команды не обязано совпадать с именем distribution или именем import.

| Сущность | Пример |
|---|---|
| Имя distribution | course-probe |
| Python import | course_probe |
| CLI-команда | probe-env |
| Точка входа | course_probe:main |

В консоли `probe-env` запускается как самостоятельная команда. Под капотом реализуется импорт main и вызов функции. На Linux созданный launcher содержит shebang с нужным Python. Точное содержимое зависит от установщика.

```mermaid
flowchart LR
    W["wheel + entry_points.txt"] --> I["Installer"]
    I --> M["site-packages/course_probe"]
    I --> E["venv/bin/probe-env"]
    E --> P["venv/bin/python"]
    P --> M
```

## 19. Проблема глобального pip install

Представь:

```text
tool-a -> dependency>=1,<2
tool-b -> dependency>=2,<3
project -> dependency>=3
```

Установить все три в один venv и получить единственную удовлетворяющую версию невозможно при таких ограничениях.

Отдельный venv для каждого — разрешает конфликт:

```text
tool-a venv: dependency 1.X
tool-b venv: dependency 2.X
project venv: dependency 3.X
```

Но вручную вести десятки окружений неудобно.

pipx и uv tool автоматизируют:
- Создание окружения приложения.
- Установку приложения и его зависимостей.
- Экспорт CLI в доступный пользователю каталог.
- Обновление и удаление приложения.
- Запуск временного CLI без постоянной установки.

> [!warning] Изоляция имеет границы
> Виртуальное окружение разделяет Python-зависимости. Оно не является песочницей безопасности: утилита исполняется с правами пользователя, может читать доступные файлы и обращаться к сети. Проверяй происхождение пакета перед установкой и запуском.

## 20. Создаём собственную CLI-утилиту для исследования

Возвращаемся в отдельный Bash, в котором сохранён LAB из раздела 14.

```bash
mkdir -p "$LAB/probe-project/src/course_probe"
cd "$LAB/probe-project"
```

Файл pyproject.toml:

```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "course-probe"
version = "0.1.0"
requires-python = ">=3.10"
dependencies = []

[project.scripts]
probe-env = "course_probe:main"

[tool.setuptools.packages.find]
where = ["src"]
```

Файл src/course_probe/__init__.py:

```python
import sys
from pathlib import Path
from importlib.metadata import version


def main():
    print("version:", sys.version.split()[0])
    print("executable:", sys.executable)
    print("prefix:", sys.prefix)
    print("base_prefix:", sys.base_prefix)
    print("module:", Path(__file__).resolve())
    print("distribution:", version("course-probe"))
```

В этом приложении нет зависимостей времени исполнения; оно использует стандартную библиотеку. Сторонний setuptools используется при сборке.

### 20.1. Сборка

```bash
uv build --wheel
ls dist
WHEEL="$PWD/dist/course_probe-0.1.0-py3-none-any.whl"
export WHEEL
python3 -m zipfile -l "$WHEEL"
```

Ожидаемые элементы:

```text
course_probe/__init__.py
course_probe-0.1.0.dist-info/METADATA
course_probe-0.1.0.dist-info/WHEEL
course_probe-0.1.0.dist-info/entry_points.txt
course_probe-0.1.0.dist-info/RECORD
```

В проверке wheel собран двумя способами: через обычный `uv build --wheel` с изоляцией build-зависимостей и через `uv build --wheel --no-build-isolation --offline` с уже установленным setuptools. Первый способ предпочтителен для стандартной изолированной сборки.

```bash
python3 - <<'PY'
import os
from zipfile import ZipFile

with ZipFile(os.environ["WHEEL"]) as z:
    print(z.read("course_probe-0.1.0.dist-info/entry_points.txt").decode())
    print(z.read("course_probe-0.1.0.dist-info/WHEEL").decode())
PY
```

Теперь одно и то же приложение установим несколькими способами, не публикуя его на PyPI.

### 20.2. Обычное проектное окружение

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python "$WHEEL"
.venv/bin/probe-env
head -1 .venv/bin/probe-env
```

Фактический вывод на проверочной машине (короткие пути ниже заменяют длинные абсолютные):

```text
version: 3.12.16
executable: LAB/project/.venv/bin/python
prefix: LAB/project/.venv
base_prefix: PREFIX_312
module: LAB/project/.venv/lib/python3.12/site-packages/course_probe/__init__.py
distribution: 0.1.0
```

Shebang:

```text
#!LAB/project/.venv/bin/python
```

LAB и PREFIX_312 обозначают абсолютные пути твоей машины. Фактическая shebang не содержит эти символические подписи.

# Часть V. pipx

## 21. Назначение pipx

pipx — менеджер установленных пользователем CLI-приложений. Он сам является приложением Python, но установленное им приложение получает своё окружение.

```text
pipx runtime
    |
    +-- tool-a venv
    |   +-- tool-a и зависимости
    |
    +-- tool-b venv
        +-- tool-b и зависимости
```

Постоянная установка:

```bash
pipx install PACKAGE
```

Временный запуск:

```bash
pipx run COMMAND
```

### 21.1. Как установить сам pipx

На Arch проверь системный пакет:

```bash
pacman -Ss '^python-pipx$'
```

Если пакет доступен, установи его штатным пакетным менеджером, следуя документации дистрибутива. Если pipx уже есть:

```bash
pipx --version
pipx environment
```

Для эксперимента не будем устанавливать pipx системно. Запустим конкретный релиз через uvx:

```bash
px() {
    uvx --python 3.12 --from 'pipx==1.8.0' pipx "$@"
}
px --version
```

Фактический результат: `1.8.0`.

Это демонстрирует, что pipx сам может работать на Python 3.12, а устанавливаемое им приложение — на другой версии.

> [!note] Версионная оговорка
> В лаборатории проверен pipx 1.8.0 с pip-backend и общей pip-средой. В актуальной документации pipx также описан uv-backend, при котором общая pip-среда не нужна. Не переносим устройство одной версии/backend на все реализации. Сверяй `pipx --version` и документацию своего релиза.

## 22. Постоянная установка приложения через pipx

```bash
export PIPX_HOME="$LAB/pipx-home"
export PIPX_BIN_DIR="$LAB/pipx-bin"
export PIPX_MAN_DIR="$LAB/pipx-man"

px environment

PY311="$(uv python find --managed-python 3.11)"
px install --python "$PY311" "$WHEEL"
px list
ls -l "$PIPX_BIN_DIR"
"$PIPX_BIN_DIR/probe-env"
```

В проверке:

```text
installed package course-probe 0.1.0, installed using Python 3.11.18
    - probe-env
```

Приложение напечатало:

```text
version: 3.11.18
executable: LAB/pipx-home/venvs/course-probe/bin/python
prefix: LAB/pipx-home/venvs/course-probe
base_prefix: LAB/python/cpython-3.11.18-linux-x86_64-gnu
module: LAB/pipx-home/venvs/course-probe/lib/python3.11/site-packages/course_probe/__init__.py
distribution: 0.1.0
```

При этом проектное окружение из раздела 20 осталось на Python 3.12.16.

### 22.1. Проверяем файлы

В pipx 1.8.0 при выбранных переменных:

```text
LAB/pipx-home/
├── venvs/
│   └── course-probe/
│       ├── bin/
│       │   ├── python
│       │   └── probe-env
│       ├── lib/
│       │   └── python3.11/
│       │       └── site-packages/
│       ├── pyvenv.cfg
│       └── pipx_metadata.json
├── shared/
├── .cache/
└── logs/
LAB/pipx-bin/
└── probe-env -> LAB/pipx-home/venvs/course-probe/bin/probe-env
```

```bash
ls -la "$PIPX_HOME/venvs/course-probe"
cat "$PIPX_HOME/venvs/course-probe/pyvenv.cfg"
head -1 "$PIPX_HOME/venvs/course-probe/bin/probe-env"
ls -l "$PIPX_BIN_DIR/probe-env"
px runpip course-probe show course-probe
```

Проверенный вывод runpip:

```text
Name: course-probe
Version: 0.1.0
Location: LAB/pipx-home/venvs/course-probe/lib/python3.11/site-packages
```

### 22.2. Почему pipx не устанавливает всё в один site-packages?

В проверяемом pip-backend общий каталог shared содержит обслуживающий pip, доступный из управляемых окружений через вспомогательную настройку путей. Зависимости самих приложений устанавливаются в отдельные venv.

```bash
ls -la "$PIPX_HOME/shared"
find "$PIPX_HOME/venvs/course-probe" -name '*.pth' -print
```

В новых версиях pipx с uv-backend создание и установка идут через uv venv и uv pip, без общего pip. Это не меняет главного свойства — отдельное окружение приложения.

## 23. Как команда попадает в PATH

pipx публикует исполняемое имя в своём bin-каталоге. На Linux это в проверенном случае символическая ссылка.

```mermaid
flowchart LR
    S["Shell: probe-env"] --> L["PIPX_BIN_DIR/probe-env"]
    L --> B["PIPX_HOME/venvs/course-probe/bin/probe-env"]
    B --> P["venv/bin/python (3.11)"]
    P --> M["course_probe.main"]
```

В лабораторном Bash:

```bash
export PATH="$PIPX_BIN_DIR:$PATH"
hash -r
command -v probe-env
probe-env
```

При использовании обычного pipx без лабораторных путей команда `pipx ensurepath` помогает добавить bin-каталог в PATH. Не вызывай её внутри этой лаборатории: она может записать временный путь в конфигурацию оболочки.

### 23.1. Активация проектного venv не меняет Python pipx-приложения

```bash
cd "$LAB/probe-project"
source .venv/bin/activate
python --version
"$PIPX_BIN_DIR/probe-env"
type -a probe-env
deactivate
```

Явный путь pipx-запуска по-прежнему использует Python 3.11, а `python` — 3.12.

Но если написать просто `probe-env` при активированном проектном окружении, оболочка найдёт одноимённую команду в .venv/bin раньше pipx-bin. Это конфликт PATH, не смешивание зависимостей.

## 24. pipx run: запуск без постоянной установки

```bash
PY313="$(uv python find 3.13)"
px run --python "$PY313" --spec "$WHEEL" probe-env
px run --python "$PY313" --spec "$WHEEL" probe-env
```

`--spec` задаёт источник distribution — в данном случае путь к wheel. Последний аргумент — имя нужной CLI-команды.

В проверке приложение оба раза запустилось на Python 3.13.5 с одним и тем же кешированным окружением:

```text
executable: LAB/pipx-home/.cache/<hash>/bin/python
prefix: LAB/pipx-home/.cache/<hash>
base_prefix: /usr
```

Пользовательская установка на 3.11 не была перезаписана. Не путай временный кеш с зарегистрированной установкой.

```bash
px list
px environment
px run --help
```

`px list` по-прежнему сообщает о постоянной установке course-probe на 3.11.

### 24.1. Установка, upgrade, inject и uninstall

Примеры для обычного pipx (не выполняй их в лаборатории, если не нужны утилиты):

```bash
pipx install 'black==25.1.0'
pipx list
pipx upgrade black
pipx uninstall black
```

Если приложение установлено с точным ограничением, upgrade учитывает это ограничение. Инъекция — добавление пакета в окружение уже установленного приложения, например плагина:

```bash
pipx inject pre-commit identify
```

Эта команда требует предварительно установленного pre-commit. Выбирай осознанно: inject меняет собственный граф зависимостей утилиты, не проект.

```bash
pipx runpip black list
```

Проверяй справку своей версии: команды и backend отличаются.

Очистка лабораторной постоянной установки:

```bash
px uninstall course-probe
px list
```

Удаляется управляемое приложение и опубликованная команда; временный кеш запусков и общий backend-кеш — отдельные сущности. Проект .venv не затрагивается.

# Часть VI. uv tool и uvx

## 25. Два режима uv tool

| Команда | Режим |
|---|---|
| uv tool install | Постоянная изолированная установка |
| uv tool run | Запуск в отдельном окружении |
| uvx | Эквивалент uv tool run |
| uv tool list | Зарегистрированные постоянные установки |
| uv tool upgrade | Обновление постоянной установки |
| uv tool uninstall | Удаление |
| uv tool dir | Каталог окружений утилит |
| uv tool dir --bin | Каталог опубликованных команд |
| uv cache dir | Каталог кеша |

uvx не создаёт зависимость в pyproject.toml проекта. Его окружение отделено от проектного.

## 26. uvx на собственном wheel

```bash
cd "$LAB/probe-project"
uvx --python 3.13 --from "$WHEEL" probe-env
uvx --python 3.13 --from "$WHEEL" probe-env
uv tool list
uv cache dir
```

В проверке:

```text
version: 3.13.5
executable: LAB/cache/archive-v0/<id>/bin/python
prefix: LAB/cache/archive-v0/<id>
base_prefix: /usr
module: LAB/cache/archive-v0/<id>/lib/python3.13/site-packages/course_probe/__init__.py
distribution: 0.1.0
```

Повторный запуск использовал тот же путь окружения. Каталог archive-v0 и формат id — наблюдаемое устройство кеша uv 0.13.15, не публичный контракт.

```bash
uv tool run --python 3.13 --from "$WHEEL" probe-env
```

Это тот же инструмент. uvx — краткое имя команды.

### 26.1. Фиксация версии CLI

Для обычных пакетов с PyPI:

```bash
uvx ruff@0.11.13 --version
uvx --from 'ruff==0.11.13' ruff --version
```

Если имя команды отличается от distribution:

```bash
uvx --from 'httpie==3.2.4' http --version
```

Версии здесь — конкретные примеры, а не рекомендации установить именно эти релизы навсегда. Если версия недоступна для выбранного интерпретатора или платформы, uv сообщит об этом.

### 26.2. Дополнительные зависимости временного окружения

```bash
uvx --with 'requests>=2.32,<3' --from "$WHEEL" probe-env
```

uv разрешает также requests в окружении инструмента, хотя наш probe-env этот пакет не импортирует. Проектный .venv и pyproject.toml от этой команды не меняются.

Флаг `--isolated` игнорирует уже постоянно установленные uv tools. Он не превращает запуск в системную песочницу.

## 27. Постоянная установка uv tool

```bash
uv tool install --python 3.13 "$WHEEL"
uv tool list
uv tool dir
uv tool dir --bin
ls -l "$UV_TOOL_BIN_DIR"
"$UV_TOOL_BIN_DIR/probe-env"
```

Фактический результат:

```text
course-probe v0.1.0
- probe-env
```

```text
version: 3.13.5
executable: LAB/tools/course-probe/bin/python
prefix: LAB/tools/course-probe
base_prefix: /usr
module: LAB/tools/course-probe/lib/python3.13/site-packages/course_probe/__init__.py
distribution: 0.1.0
```

Обрати внимание на разницу пути prefix:

```text
uvx:              LAB/cache/archive-v0/<id>
uv tool install:  LAB/tools/course-probe
```

Первая среда — кешируемая, удаляемая вместе с кешем. Вторая — зарегистрированная установка, не уничтожается при обычном завершении команды.

```bash
ls -la "$UV_TOOL_DIR/course-probe"
cat "$UV_TOOL_DIR/course-probe/pyvenv.cfg"
head -1 "$UV_TOOL_DIR/course-probe/bin/probe-env"
```

В проверке на Linux bin-каталог содержит symlink на launcher в постоянном venv.

В обычном, не лабораторном окружении `uv tool update-shell` настраивает доступ к опубликованным командам через PATH. Здесь достаточно:

```bash
export PATH="$UV_TOOL_BIN_DIR:$PATH"
hash -r
command -v probe-env
probe-env
```

Только если uvx не требует иной версии, он может использовать уже установленный инструмент. Для независимого эксперимента используй `uvx --isolated --from ...` или запускай временный режим до постоянной установки.

Очистка постоянного инструмента:

```bash
uv tool uninstall course-probe
uv tool list
```

Фактический ответ:

```text
Uninstalled 1 executable: probe-env
```

## 28. uv run и uvx — принципиальная разница

```bash
uv run pytest
uvx pytest
```

Обе команды могут открыть pytest. Однако делают это в разных контекстах.

| Свойство | uv run pytest | uvx pytest |
|---|---|---|
| Контекст | Проект | Независимый инструмент |
| Установленный проект | По правилам sync проекта | Не устанавливается автоматически |
| Проектные зависимости | По pyproject.toml и uv.lock | Не наследуются автоматически |
| Версия pytest | Проектная, если объявлена зависимостью | Запрошенная отдельно/кешируемая |
| Назначение | Тесты проекта | Отдельный запуск утилиты |

`uv run` работает с окружением проекта и при обычном вызове выполняет необходимую синхронизацию. `uvx` строит отдельный контекст, даже если текущий рабочий каталог принадлежит проекту.

Утилита, запущенная в отдельном venv, по-прежнему видит файлы рабочего каталога; разделены Python-окружения, а не файловая система.

### 28.1. Что правильно выбрать для разработки

- Formatter/linter для разовой проверки: `uvx ruff check .`.
- Formatter/linter как часть воспроизводимого проекта: `uv add --dev ruff`, `uv run ruff check .`.
- pytest с тестами, импортирующими проект: `uv add --dev pytest`, `uv run pytest`.
- Личная постоянная CLI-утилита: `uv tool install PACKAGE` или `pipx install PACKAGE`.
- Утилита с собственными плагинами: отдельное tool-окружение с явно заданными дополнительными требованиями.

Не нужно добавлять все личные программы в dev-зависимости каждого проекта.

## 29. Где что хранится: полная карта

На одной Linux-машине могут одновременно существовать:

```text
/usr/bin/python3                   # Системный интерпретатор
~/.pyenv/versions/...              # Управляемые pyenv установки
~/.pyenv/shims/...                 # Посредники pyenv
~/.local/share/uv/python/...       # Управляемые uv установки
~/projects/myapp/.venv/...         # Окружение проекта
~/projects/myapp/pyproject.toml    # Декларация проекта
~/projects/myapp/uv.lock           # Разрешённые зависимости
~/.local/share/uv/tools/...        # Постоянные uv tools
~/.cache/uv/...                    # Кеш uv, включая временные окружения
~/.local/share/pipx/venvs/...      # Постоянные pipx tools (обычная раскладка)
~/.local/bin/...                   # Опубликованные имена (не сами venv)
```

Пути зависят от XDG, HOME, конфигурации, версии инструментов и переменных окружения. Узнаём реальные, а не угадываем.

```bash
pyenv root
uv python dir
uv python dir --bin
uv tool dir
uv tool dir --bin
uv cache dir
pipx environment
```

Для каждой команды требуется соответствующий установленный инструмент.

### 29.1. Проверенная матрица одного wheel

В лаборатории собран один course_probe-0.1.0-py3-none-any.whl:

| Способ | Python | Prefix в проверке |
|---|---|---|
| uv pip install в проектный .venv | 3.12.16 | project/.venv |
| pipx install | 3.11.18 | pipx-home/venvs/course-probe |
| pipx run | 3.13.5 | `pipx-home/.cache/<hash>` |
| uvx | 3.13.5 | `cache/archive-v0/<id>` |
| uv tool install | 3.13.5 | tools/course-probe |

Один исходный wheel, пять окружений, три версии Python. Все успешные запуски вывели `distribution: 0.1.0`.

# Часть VII. Диагностика, системный Python и выбор инструментов

## 30. Разбор частых проблем

### 30.1. Я установил библиотеку, но import не работает

```bash
type -a python python3 pip
python -c 'import sys; print(sys.executable); print(sys.prefix)'
python -m pip --version
pip --version
```

Если пути отличаются, внешний pip и Python относятся к разным окружениям. Используй pip как модуль выбранного Python или явно направь uv pip:

```bash
uv pip list --python .venv/bin/python
```

У venv, созданного uv без --seed, pip может отсутствовать. Отсутствие pip в таком окружении не означает поломку Python: uv pip работает без необходимости устанавливать pip внутрь venv.

### 30.2. Я сменил .python-version, но Python не изменился

Проверяй в таком порядке:

```bash
pwd
cat .python-version
type -a python
echo "${VIRTUAL_ENV:-<none>}"
echo "${PYENV_VERSION:-<none>}"
python -c 'import sys; print(sys.executable); print(sys.version)'
uv python find
```

Возможные объяснения:
- Активирован старый venv.
- Bash не настроен для pyenv shims.
- PYENV_VERSION перекрывает локальный pin pyenv.
- .python-version не читается обычной командой python вне менеджера.
- Проектное окружение ещё не пересинхронизировано после изменения pin.

### 30.3. Команда приложения не найдена

```bash
type -a probe-env
printf '%s\n' "$PATH" | tr ':' '\n'
uv tool list
uv tool dir --bin
pipx list
pipx environment
```

Если приложение зарегистрировано, но опубликованный bin-каталог отсутствует в PATH, добавь корректный путь через соответствующий инструмент. В лаборатории достаточно временного export.

### 30.4. Команда запустилась не той версией

```bash
type -a probe-env
command -v probe-env
ls -l "$(command -v probe-env)"
head -1 "$(readlink -f "$(command -v probe-env)")"
```

Последняя команда рассчитана на текстовый launcher в Linux; если это ELF, `file -L` сначала покажет тип.

При наличии одинакового имени в pipx-bin, uv-tool-bin и .venv/bin выигрывает порядок PATH. Избегай параллельной постоянной установки одной утилиты через несколько менеджеров без явной причины.

### 30.5. externally-managed-environment

На дистрибутивах, использующих маркер EXTERNALLY-MANAGED (PEP 668), pip блокирует установку в управляемую ОС среду при соответствующих условиях.

Это защита границы между системным пакетным менеджером и Python-установщиком.

- Библиотеки проекта → проектный venv.
- CLI-программы → pipx или uv tool.
- Системные компоненты → пакетный менеджер ОС.
- Отдельные версии → pyenv или uv python.

Не решай эту ошибку с помощью `sudo pip install` или отключения защиты системной среды. PEP 668 не является причиной отказаться от pip внутри собственного venv.

### 30.6. Почему venv не переносится на другую машину

- Она содержит ссылки на базовую установку.
- Launcher имеет абсолютные пути в shebang.
- Платформенные пакеты привязаны к ABI и ОС.
- Внешние системные библиотеки также нужны.

Переносим исходный код, декларацию проекта, lock-файл и инструкции выбора Python. Окружение создаём из них заново. Следующий этап разберёт и другие варианты доставки.

## 31. Дерево решений

```mermaid
flowchart TD
    A["Что нужно сделать?"]
    A --> B["Установить другую версию Python"]
    A --> C["Создать окружение проекта"]
    A --> D["Запустить программу из Python-пакета"]
    B --> B1["pyenv или uv python"]
    C --> C1["python -m venv / uv sync / Poetry"]
    D --> E{"Разовая утилита?"}
    E -->|Да| F["uvx / pipx run"]
    E -->|Нет| G{"Часть проектного процесса?"}
    G -->|Да| H["dev dependency + uv run"]
    G -->|Нет| I["uv tool install / pipx install"]
```

### 31.1. Карта ответственности

| Инструмент | Главный объект | Результат |
|---|---|---|
| pyenv install | Версия Python | Установка интерпретатора |
| pyenv local | Выбор Python | .python-version |
| uv python install | Версия Python | Управляемая установка |
| uv python pin | Запрос версии | .python-version |
| python -m venv | Базовый Python | Изолированное окружение |
| uv sync | Проект | Синхронизированный .venv |
| pip install | Distribution | Пакет в выбранном окружении |
| pipx install | CLI application | Собственный venv и команда |
| pipx run | CLI application | Временное окружение и запуск |
| uv tool install | CLI application | Собственный venv и команда |
| uvx | CLI application | Временный контекст и запуск |
| uv run | Проектная команда | Запуск в проектном контексте |

# Часть VIII. Закрепление

## 32. Контрольные задания

### Задание 1. Инвентаризация

1. Покажи все доступные Python через `type -a` и `uv python list --only-installed`.
2. Определи точный executable каждого Python.
3. Выведи sys.prefix, sys.base_prefix и SOABI.
4. Объясни, почему два Python разных версий могут существовать параллельно.

### Задание 2. Pin

1. Создай пустой проект с requires-python >=3.11,<3.14.
2. Поставь pin 3.12 и запусти uv sync.
3. Смени pin на 3.13, не выполняя sync.
4. Сравни .python-version и .venv/bin/python --version.
5. Выполни sync и повтори проверку.

Ожидаемое свойство: pin сам по себе не пересоздаёт окружение; совместимый Python выбирается при последующей синхронизации.

### Задание 3. CLI без PyPI

1. Собери wheel из раздела 20.
2. Установи его в проектный venv на 3.12.
3. Установи через pipx на 3.11.
4. Запусти через uvx на 3.13.
5. Сравни пять диагностических полей.
6. Объясни, почему distribution во всех случаях один и тот же, а prefix различается.

### Задание 4. PATH

1. Установи course-probe через uv tool.
2. Добавь его bin-каталог в PATH.
3. Активируй проектный .venv с той же командой.
4. Выполни type -a probe-env.
5. Запусти первый найденный probe-env и явный путь постоянной установки.
6. Объясни разницу.

### Задание 5. Очистка

1. Удали course-probe через pipx и uv tool.
2. Проверь их списки.
3. Проверь, что проектная .venv не удалена.
4. Заверши экспериментальный Bash командой exit.
5. Если лаборатория больше не нужна, удали только её точный временный каталог после проверки пути.

Не удаляй установленный системный Python, общий uv cache или каталог всех pipx-приложений.

## 33. Вопросы и ответы

<details>
<summary>pyenv создаёт виртуальное окружение?</summary>

Нет. Основная роль pyenv — установка и выбор Python. Отдельный плагин pyenv-virtualenv добавляет управление виртуальными окружениями, но обычный pyenv local меняет только выбор интерпретатора.

</details>

<details>
<summary>Почему pipx сам написан на Python, но способен запустить программу на другой версии?</summary>

Python, на котором выполняется менеджер, и Python, который менеджер использует для создания целевого venv, — разные процессы и разные установки.

</details>

<details>
<summary>Если я установил Python через uv, должна ли команда python измениться?</summary>

Нет. Установка управляемого интерпретатора и разрешение имени python оболочкой — разные операции. uv может выбрать этот интерпретатор при собственном вызове, даже если обычный python в shell продолжает ссылаться на другое место.

</details>

<details>
<summary>Может ли uv использовать Python, установленный pyenv?</summary>

Да. uv поддерживает обнаружение неуправляемых им интерпретаторов. При неоднозначном выборе передай абсолютный путь через --python. Для uv подобная установка классифицируется как system Python.

</details>

<details>
<summary>Что будет, если удалить кеш uvx?</summary>

Кешированное окружение не является постоянной установкой. Оно будет заново создано при последующем запуске при наличии нужных дистрибутивов или доступа к источнику.

</details>

<details>
<summary>Утилита из pipx защищена от чтения моих файлов?</summary>

Нет. venv изолирует зависимости Python, а не права системного процесса.

</details>

<details>
<summary>Почему uvx pytest иногда не может импортировать мой проект?</summary>

Потому что изолированный tool-venv не наследует автоматически установленный проект и его зависимости. Если тесты работают именно с проектом, объяви pytest dev-зависимостью и используй uv run pytest.

</details>

<details>
<summary>Можно ли считать .python-version lock-файлом?</summary>

Нет. Он фиксирует запрос версии интерпретатора, но не транзитивные зависимости, версии пакетов и артефакты установки.

</details>

## 34. Что проверено в реальной лаборатории

Дата проверки: 27.12.2026.

- Linux x86_64.
- uv 0.13.15.
- pipx 1.8.0, pip-backend.
- CPython 3.12.16 и CPython 3.13.5 уже присутствовали.
- CPython 3.11.18 установлен командой uv python install 3.11 --no-bin.
- Изменение pin 3.12 → 3.13 → 3.11, пересоздание venv при uv sync.
- Создание двух независимых окружений; проверка ABI.
- Сборка локального pure-Python wheel с setuptools и без публикации.
- Запуск одного wheel как CLI через venv, pipx install, pipx run, uvx и uv tool install.
- Сравнение executable, prefix, base_prefix, пути модуля.
- Повторные вызовы pipx run и uvx использовали кеш.
- Постоянные pipx и uv tool установки удалены штатными командами.

pyenv 2.9.1 получен из официального репозитория в отдельный лабораторный каталог через архив исходников. Проверка git clone сначала завершилась ошибкой доверия TLS; загрузка архива через curl с включённой проверкой сертификата прошла. Для эксперимента с shims вручную зарегистрированы пути к двум ранее установленным Python через отдельные каталоги versions/3.12.16/bin и versions/3.13.5/bin со ссылками исключительно на python, python3 и соответствующее версионное имя. Это стенд для проверки механизма выбора, не способ установки CPython в обычном проекте.

Фактический результат с сокращёнными путями:

```text
pyenv versions:
  system
  3.12.16
* 3.13.5 (set by LAB/shim-demo/.python-version)

command -v python3:
  LAB/pyenv-lab/shims/python3

pyenv which python3:
  LAB/pyenv-lab/versions/3.13.5/bin/python3

python3 --version:
  Python 3.13.5

cd child:
  3.13.5 (set by LAB/shim-demo/.python-version)

pyenv shell 3.12.16:
  3.12.16 (set by PYENV_VERSION environment variable)
  Python 3.12.16

pyenv shell --unset:
  3.13.5 (set by LAB/shim-demo/.python-version)
  Python 3.13.5
```

Сборка CPython из исходников командой pyenv install не выполнялась. Разделы о python-build и зависимостях компиляции опираются на официальную документацию.

Практические команды с PyPI-пакетами и пакетом Arch приведены как дополнительные варианты использования; проверены не все из них. Windows и macOS не тестировались. Команды написаны для Linux/Bash.

## 35. Итоговая шпаргалка

```bash
# Какой Python запущен?
python -c 'import sys; print(sys.version); print(sys.executable); print(sys.prefix); print(sys.base_prefix)'

# Как PATH выбирает команду?
type -a python
command -v python

# Версии pyenv
pyenv versions
pyenv version
pyenv which python
pyenv local 3.12

# Версии uv
uv python list --only-installed
uv python install 3.12
uv python pin 3.12
uv sync
uv run python --version

# Отдельный venv
uv venv --python 3.12 .venv
.venv/bin/python --version

# Постоянная утилита
pipx install black
pipx list
# либо (не оба для одного CLI без необходимости)
uv tool install black
uv tool list

# Разовый запуск
pipx run black --version
uvx black --version

# Проектная зависимость
uv add --dev pytest
uv run pytest
```

> [!success] Что нужно запомнить
> 1. Python executable, базовая установка, venv и distribution — разные сущности.
> 2. pyenv выбирает версию через shim; uv управляет версиями и выбирает Python внутри своих команд.
> 3. Изменение .python-version не заменяет уже существующее окружение самостоятельно.
> 4. pipx и uv tool устанавливают CLI в собственные окружения и публикуют команды.
> 5. uvx и pipx run используют временные/кешируемые окружения.
> 6. Для тестов и разработки воспроизводимого проекта зависимости должны быть объявлены в проекте.
> 7. Для запуска чужого CLI не требуется засорять проектный site-packages.
> 8. Виртуальное окружение не является форматом доставки и не является защитной песочницей.

## 36. Официальные источники и следующий этап

- [CPython: venv](https://docs.python.org/3/library/venv.html)
- [CPython: sys](https://docs.python.org/3/library/sys.html)
- [CPython: sysconfig](https://docs.python.org/3/library/sysconfig.html)
- [pyenv: README, How It Works](https://github.com/pyenv/pyenv#how-it-works)
- [pyenv: Suggested build environment](https://github.com/pyenv/pyenv/wiki#suggested-build-environment)
- [uv: Python versions](https://docs.astral.sh/uv/concepts/python-versions/)
- [uv: Installing Python](https://docs.astral.sh/uv/guides/install-python/)
- [uv: Storage](https://docs.astral.sh/uv/reference/storage/)
- [uv: Tools](https://docs.astral.sh/uv/concepts/tools/)
- [uv: Using tools](https://docs.astral.sh/uv/guides/tools/)
- [uv: CLI reference](https://docs.astral.sh/uv/reference/cli/)
- [pipx: документация](https://pipx.pypa.io/stable/)
- [pipx: релиз 1.8.0](https://github.com/pypa/pipx/releases/tag/1.8.0)
- [pipx: How pipx works](https://pipx.pypa.io/stable/explanation/how-pipx-works.html)
- [PyPA: Platform compatibility tags](https://packaging.python.org/en/latest/specifications/platform-compatibility-tags/)
- [PyPA: Externally managed environments](https://packaging.python.org/en/latest/specifications/externally-managed-environments/)
- [PyPA: Entry points](https://packaging.python.org/en/latest/specifications/entry-points/)

### Следующий этап — 09. Доставка проекта

Как отправить готовый продукт другому человеку или развернуть его на сервере:

- Исходный код + воспроизводимое окружение.
- Wheel и index.
- Docker-образ.
- Серверное приложение.
- Исполняемый файл, собранный PyInstaller.
- Границы переносимости и выбора формата доставки.

Вернуться к карте курса: [[00_Python_Engineering_Roadmap]].
