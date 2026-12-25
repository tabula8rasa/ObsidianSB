## 1. Интерпретатор

Команда `python main.py` делает следующее:

1. Читает исходный текст.
2. Компилирует его в байт-код.
3. Выполняет байт-код в виртуальной машине Python.

Байт-код **импортированных** модулей кэшируется в папке `__pycache__` (файлы `.pyc`). Для запускаемого файла кэш не создаётся. Папку можно удалить, она появится заново.

Какой интерпретатор запускается (их в системе может быть несколько):

```bash
python -c "import sys; print(sys.executable); print(sys.version)"
```

## 2. Модули и пакеты

- **Модуль**: один файл `.py`.
- **Пакет**: папка с модулями. Обычно в ней лежит `__init__.py`, который выполняется при первом импорте пакета.

Создайте проект для экспериментов:

```
lesson1/
├── main.py
└── app/
    ├── __init__.py      # пустой
    └── greet.py
```

```python
# app/greet.py
print(f"выполняется greet, __name__ = {__name__}")

def hello(name):
    return f"Привет, {name}"

if __name__ == "__main__":
    print(hello("из greet"))
```

```python
# main.py
from app.greet import hello
from app.greet import hello   # повторный импорт

print(f"выполняется main, __name__ = {__name__}")
print(hello("мир"))
```

Запустите `python main.py` из папки `lesson1`:

```
выполняется greet, __name__ = app.greet
выполняется main, __name__ = __main__
Привет, мир
```

Что здесь видно:

- Импорт **выполняет** весь код модуля сверху вниз.
- Выполняется он один раз, дальше модуль берётся из кэша `sys.modules`.
- У запускаемого файла `__name__` равен `"__main__"`, у импортированного это имя модуля. Поэтому блок `if __name__ == "__main__":` не срабатывает при импорте.

## 3. `sys.path`: где Python ищет модули

Сначала проверяются уже загруженные и встроенные модули. Затем по порядку просматриваются папки из `sys.path`:

1. Стартовая папка (зависит от способа запуска).
2. Папки из переменной окружения `PYTHONPATH`, если она задана.
3. Стандартная библиотека.
4. `site-packages`, куда ставит библиотеки `pip`.

Берётся **первое** совпадение. Посмотреть список:

```bash
python -c "import sys; print(*sys.path, sep='\n')"
```

## 4. `python file.py` и `python -m module`

|Команда|Что первым попадает в `sys.path`|
|---|---|
|`python app/greet.py`|папка файла, то есть `lesson1/app`|
|`python -m app.greet`|текущая папка, то есть `lesson1`|

Проверим. Добавьте файл:

```python
# app/cli.py
from app.greet import hello

print(hello("cli"))
```

```bash
python app/cli.py     # ModuleNotFoundError: No module named 'app'
python -m app.cli     # работает
```

В первом случае поиск начинается внутри `app`, и папки `app` там нет.

Теперь замените импорт на **относительный**:

```python
from .greet import hello
```

`python -m app.cli` работает, а `python app/cli.py` падает с `attempted relative import with no known parent package`: запущенный напрямую файл не знает, что он часть пакета.

**Правило:** код внутри пакета запускайте через `-m` из корня проекта.

## 5. `__main__.py`

```python
# app/__main__.py
from .greet import hello

print(hello("из пакета"))
```

Теперь работает `python -m app`.

## 6. Частая ловушка: совпадение имён

Создайте в `lesson1` два файла:

```python
# random.py
x = 1
```

```python
# dice.py
import random
print(random.randint(1, 6))
```

`python dice.py` выдаст `AttributeError`: вместо стандартного `random` импортировался ваш файл. Выведите `random.__file__`, чтобы это увидеть, затем удалите `random.py`.

## Проверьте себя

1. Что напечатает `python app/greet.py`?
2. Что напечатает `python -c "import app.greet"`?
3. Почему `python -m app/cli.py` неверно?
4. В `main.py` добавили `import sys; print("app.greet" in sys.modules)` после импортов. Что выведется?

Сначала ответьте сами, потом запустите.

<br>

**Ответы:**

1. `выполняется greet, __name__ = __main__`, затем `Привет, из greet`.
2. Только `выполняется greet, __name__ = app.greet`.
3. После `-m` пишется имя модуля через точки, а не путь: `python -m app.cli`.
4. `True`.

Если всё понятно, дальше урок 2: `pip`, PyPI и `site-packages`.