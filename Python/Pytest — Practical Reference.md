---
tags:
  - python
  - testing
  - pytest
  - data-engineering
aliases:
  - Pytest
  - Pytest Cheat Sheet
---

# Pytest — Pract# Лекс Фридман Подкастical Reference

> [!abstract] Ментальная модель
> **Collection → Setup → Call → Teardown → Report.** Pytest обнаруживает тесты, формирует отдельные test items, разрешает зависимости через fixtures, выполняет тесты, освобождает ресурсы и формирует отчёт.
>
> Pytest — тестовый фреймворк и runner. Mocking предоставляет стандартный `unittest.mock`; асинхронное тестирование, coverage и параллелизм расширяются плагинами.

## 1. Основы

```bash
python -m pip install pytest
python -m pytest
```

| Сущность | Назначение |
|---|---|
| Test module | Файл `test_*.py` или `*_test.py` |
| Test function | Функция `test_*` |
| Test class | Класс `Test*` без собственного `__init__`, с методами `test_*` |
| Test item | Отдельный собранный сценарий, включая каждый набор параметров |
| Node ID | Уникальное имя сценария в рамках collection: `tests/test_math.py::test_add[positive]` |
| Fixture | Именованная зависимость теста: данные, объект, соединение, окружение |
| Marker | Метаданные сценария и способ управления его выполнением |
| Hook | Точка расширения жизненного цикла pytest |
| Plugin | Расширение pytest: hooks, fixtures, CLI, отчёты |

Типичная структура проекта:

```text
project/
├── pyproject.toml
├── src/
│   └── myapp/
└── tests/
    ├── conftest.py
    ├── unit/
    │   └── test_services.py
    └── integration/
        ├── conftest.py
        └── test_database.py
```

`assert actual == expected` — стандартное выражение Python. Pytest переписывает assertions в тестовых модулях при импорте и добавляет диагностику сравнения: фактические значения, различия коллекций и другие детали.

| Статус | Значение |
|---|---|
| PASSED | Тест выполнен успешно |
| FAILED | Ошибка в фазе выполнения теста |
| ERROR | Ошибка collection, setup или teardown |
| SKIPPED | Сценарий пропущен |
| XFAIL | Ожидаемое падение |
| XPASS | Тест, отмеченный xfail, неожиданно прошёл; при strict=True это ошибка suite |

## 2. CLI — запуск, отбор, диагностика

| Команда / аргумент | Действие |
|---|---|
| `pytest` | Запустить весь suite |
| `pytest tests/unit/` | Запустить директорию |
| `pytest tests/test_math.py` | Запустить модуль |
| `pytest tests/test_math.py::test_add` | Запустить функцию |
| `pytest tests/test_math.py::TestMath::test_add` | Запустить метод |
| `pytest 'tests/test_math.py::test_add[positive]'` | Запустить один набор параметров |
| `pytest -k "payment and not refund"` | Отбор по выражению из имён и ключевых слов |
| `pytest -m "integration and not slow"` | Отбор по markers |
| `pytest --collect-only -q` | Показать collection без выполнения тестов |
| `pytest -x` / `--maxfail=3` | Остановиться после первого / третьего failure или error |
| `pytest --lf` | Запустить тесты, упавшие в предыдущем запуске |
| `pytest --ff` | Выполнить ранее упавшие тесты первыми |
| `pytest -v` / `-vv` / `-q` | Изменить детализацию отчёта |
| `pytest -s` | Отключить перехват stdout/stderr |
| `pytest --capture=tee-sys` | Показывать Python-вывод и одновременно перехватывать его |
| `pytest --tb=short` | Короткий traceback; другие варианты: long, line, native, no, auto |
| `pytest -ra` | Сводка по статусам, кроме passed |
| `pytest --showlocals` | Вывести локальные переменные в traceback |
| `pytest --durations=10` | Показать десять самых медленных фаз |
| `pytest --pdb` | Войти в debugger при ошибке |
| `pytest --trace` | Войти в debugger в начале теста |
| `pytest --setup-show` | Показать создание и завершение fixtures |
| `pytest --fixtures` | Список доступных fixtures |
| `pytest --fixtures-per-test` | Fixtures, используемые каждым тестом |
| `pytest --markers` | Список маркеров |
| `pytest --trace-config` | Показать зарегистрированные плагины и conftest |
| `pytest --cache-clear` | Очистить кеш предыдущих запусков |
| `pytest --junitxml=report.xml` | XML-отчёт для CI |
| `pytest --doctest-modules` | Собрать doctest из Python-модулей |
| `pytest --help` | Все параметры текущей установки, включая плагины |

`python -m pytest` запускает pytest выбранным интерпретатором и добавляет текущую директорию в `sys.path`. `pytest` использует установленный console script.

**Exit codes:** 0 — успешно; 1 — тесты с ошибками; 2 — прерывание пользователем; 3 — внутренняя ошибка; 4 — ошибка использования CLI; 5 — тесты не собраны.

## 3. Fixtures — dependency injection и lifecycle

Pytest сопоставляет аргумент тестовой функции с именем fixture. Fixture сама может запрашивать другие fixtures. В пределах одного экземпляра fixture повторный запрос возвращает закешированный результат.

```python
import pytest

@pytest.fixture
def account():
    return {"balance": 100}

@pytest.fixture
def connection():
    conn = connect()              # setup
    try:
        yield conn                # объект для теста
    finally:
        conn.close()              # teardown

def test_balance(account):
    assert account["balance"] == 100
```

| Параметр `@pytest.fixture(...)` | Назначение |
|---|---|
| `scope="function"` | Новый экземпляр для каждого теста (default) |
| `scope="class"` | Экземпляр на тестовый класс |
| `scope="module"` | Экземпляр на модуль |
| `scope="package"` | Экземпляр на пакет |
| `scope="session"` | Экземпляр на сессию pytest в процессе |
| `autouse=True` | Активировать fixture без указания аргумента в доступных ей тестах |
| `params=[...]` | Создать сценарии для каждого параметра; значение через `request.param` |
| `ids=[...]` / callable | Задать идентификаторы параметров |
| `name="alias"` | Объявить fixture под другим именем |

- `return` — вернуть ресурс или данные.
- `yield` — разделить setup и teardown; fixture должна сделать ровно один yield.
- `request.addfinalizer(callback)` — зарегистрировать cleanup вручную; регистрировать после успешного создания ресурса.
- Factory fixture — возвращает функцию, создающую несколько независимых объектов; fixture управляет их cleanup.
- `request.getfixturevalue("name")` — динамический запрос fixture; для обычных зависимостей предпочтительны явные аргументы.
- `@pytest.mark.usefixtures("name")` — выполнить fixture при тесте без получения её значения.
- Порядок setup определяется scope (широкий перед узким), зависимостями и autouse; порядок объявления сам по себе его не задаёт.
- Teardown происходит в обратном порядке создания успешно инициализированных fixtures.
- Fixture широкого scope не может зависеть от fixture более узкого scope: `ScopeMismatch`.
- При параметризации даже fixture широкого scope может создаваться несколько раз в пределах этого scope.

### Выбор scope

| Ресурс | Scope |
|---|---|
| Словарь, объект доменной модели, тестовые строки | function |
| Транзакция БД, временные изменения окружения | function |
| Engine, контейнер БД, тяжёлая SparkSession | session, если ресурс безопасно переиспользовать |
| Данные конкретного модуля | module |

Не хранить изменяемое состояние между тестами без явного сброса.

## 4. conftest.py

- Локальный pytest-плагин: fixtures, hooks, параметры сборки и тестирования.
- Pytest загружает его автоматически; импортировать fixtures из `conftest.py` не нужно.
- Fixtures доступны тестам в директории и её дочерних директориях.
- Дочерний `conftest.py` может дополнить или переопределить fixture родителя.
- Тест может искать fixture вверх по иерархии, но не в соседних или дочерних директориях.
- Более локальное определение с тем же именем переопределяет внешнее.
- Общий прикладной код лучше вынести в обычные Python-модули; в conftest — тестовая инфраструктура.
- Hooks запускаются согласно правилам конкретного hook; глобальные настройки размещать в корневом conftest или плагине.

## 5. Parametrization

```python
@pytest.mark.parametrize(
    "amount,expected",
    [
        pytest.param(10, True, id="valid"),
        pytest.param(-1, False, id="negative"),
        pytest.param(0, False, id="zero"),
    ],
)
def test_amount(amount, expected):
    assert (amount > 0) is expected
```

| Механизм | Когда применять |
|---|---|
| `@pytest.mark.parametrize("x", [1, 2])` | Один аргумент, несколько сценариев |
| `@pytest.mark.parametrize("x,y", [(1,2), (3,4)])` | Связанные наборы аргументов |
| Несколько декораторов parametrize | Декартово произведение параметров |
| `ids=["a", "b"]` или функция | Читаемые Node IDs |
| `pytest.param(value, id=..., marks=...)` | Маркер или ID отдельного сценария |
| `@pytest.fixture(params=[...])` | Переиспользовать набор ресурсов во всех зависимых тестах |
| `indirect=True` | Передать параметры в fixtures через `request.param` |
| `indirect=["db"]` | Передать только выбранные параметры в fixtures |
| `pytest_generate_tests(metafunc)` | Динамическая параметризация во время collection |

**Direct vs indirect:** direct передаёт значение непосредственно в тест. Indirect использует значение как вход для построения fixture во время setup (например, тип БД → подключение).

Параметры передаются без копирования: мутация словаря или списка может повлиять на последующие сценарии, если они используют тот же объект.

## 6. Markers

| API | Назначение |
|---|---|
| `@pytest.mark.skip(reason="...")` | Пропустить тест всегда |
| `@pytest.mark.skipif(condition, reason="...")` | Пропустить при выполнении условия |
| `@pytest.mark.xfail(reason="...")` | Ожидать падение |
| `@pytest.mark.xfail(strict=True)` | Считать неожиданный успех ошибкой suite |
| `@pytest.mark.xfail(raises=ValueError)` | Ожидать конкретный тип исключения |
| `@pytest.mark.xfail(run=False)` | Пометить как xfail, не выполняя тест |
| `@pytest.mark.integration` | Пользовательская категория |
| `pytestmark = pytest.mark.integration` | Пометить все тесты модуля |
| `pytest.skip("reason")` | Пропустить из тела теста или fixture |
| `pytest.xfail("reason")` | Немедленно завершить сценарий как ожидаемо упавший |
| `pytest.importorskip("pyspark")` | Пропустить при недоступности требуемого модуля |

Custom markers регистрировать в конфигурации. `--strict-markers` превращает неизвестный marker в ошибку.

**skip ≠ xfail:** skip не проверяет поведение; xfail по умолчанию выполняет тест и фиксирует известный дефект.

## 7. Assertions, исключения, warnings

| API | Проверка |
|---|---|
| `assert result == expected` | Равенство значений |
| `assert condition, "description"` | Условие и диагностическое сообщение |
| `assert item in collection` | Принадлежность |
| `assert obj is None` | Идентичность объекта |
| `assert actual == pytest.approx(expected, rel=1e-6, abs=1e-9)` | Численное равенство с допуском |
| `with pytest.raises(ValueError): ...` | Ожидаемое исключение или его подкласс |
| `with pytest.raises(ValueError, match="invalid"): ...` | Исключение и regex для сообщения |
| `with pytest.raises(ValueError) as exc: ...` | Доступ к `exc.value`, `exc.type`, `exc.traceback` |
| `with pytest.warns(DeprecationWarning, match="old"): ...` | Ожидаемый warning |
| `pytest.fail("reason")` | Явно провалить тест |

```python
def test_invalid_amount():
    with pytest.raises(ValueError, match="negative"):
        validate_amount(-1)
```

- Внутри `raises` оставлять только операцию, которая должна вызвать исключение.
- Для точного типа использовать `exc.type is ValueError`.
- В `pytest.approx` относительный допуск вычисляется относительно expected; явно задавать допуски для предметной области.
- Для денежных значений использовать точную арифметику (`Decimal`, целые минимальные единицы) при сравнении точного результата.

## 8. Mocking — подмена зависимостей

`unittest.mock` — стандартная библиотека Python, не часть ядра pytest. `pytest-mock` предоставляет fixture `mocker` для удобного управления mocks и patches.

| API | Назначение |
|---|---|
| `Mock()` | Подставной объект, запись обращений и вызовов |
| `MagicMock()` | Mock с поддержкой специальных методов: `__enter__`, `__iter__` и др. |
| `AsyncMock()` | Подмена async callable; поддержка await и его проверок |
| `patch("module.name")` | Временно заменить объект в указанном namespace |
| `patch.object(obj, "attr")` | Заменить атрибут существующего объекта |
| `patch.dict(mapping, {...})` | Временно изменить mapping |
| `return_value=value` | Задать результат вызова |
| `side_effect=Exception(...)` | Вызвать исключение |
| `side_effect=[v1, v2]` | Последовательность результатов |
| `side_effect=callable` | Вычислить результат вызова |
| `spec=RealClass` | Ограничить доступ к атрибутам интерфейсом |
| `spec_set=RealClass` | Ограничить чтение и присваивание атрибутов |
| `autospec=True` | Создать mock с реальным интерфейсом и проверкой сигнатур |
| `create_autospec(fn)` | Создать mock с проверкой сигнатуры |
| `reset_mock()` | Сбросить историю вызовов; не сбрасывает return_value/side_effect по умолчанию |

### Проверка взаимодействий

| Метод / атрибут | Назначение |
|---|---|
| `assert_called()` / `assert_not_called()` | Был ли вызов |
| `assert_called_once()` | Ровно один вызов |
| `assert_called_with(...)` | Аргументы последнего вызова |
| `assert_called_once_with(...)` | Ровно один вызов с аргументами |
| `assert_any_call(...)` | Наличие вызова с аргументами |
| `assert_has_calls([call(...)], any_order=True)` | Наличие нескольких вызовов |
| `call_count`, `call_args`, `call_args_list` | История вызовов |
| `assert_awaited_once_with(...)` | Проверка await для AsyncMock |
| `await_count`, `await_args_list` | История await |

**Patch where it is looked up:** если `app.service` содержит `from app.api import fetch`, подменять `app.service.fetch`, а не `app.api.fetch`.

```python
def test_service(mocker):
    fetch = mocker.patch("app.service.fetch", autospec=True, return_value=42)
    assert service.get_value() == 42
    fetch.assert_called_once()
```

### monkeypatch (встроенная fixture)

Временно меняет реальные объекты и окружение; восстанавливает изменения по окончании fixture.

| Метод | Действие |
|---|---|
| `monkeypatch.setattr(obj, "name", value)` | Подмена атрибута |
| `monkeypatch.delattr(obj, "name")` | Удаление атрибута |
| `monkeypatch.setitem(mapping, key, value)` | Подмена элемента mapping |
| `monkeypatch.delitem(mapping, key)` | Удаление элемента mapping |
| `monkeypatch.setenv("KEY", "value")` | Установка переменной окружения |
| `monkeypatch.delenv("KEY", raising=False)` | Удаление переменной окружения |
| `monkeypatch.chdir(path)` | Изменение рабочей директории |
| `monkeypatch.syspath_prepend(path)` | Добавление пути в начало sys.path |
| `with monkeypatch.context() as m: ...` | Ограничить время действия подмены блоком |

**Выбор:** `monkeypatch` — изменить окружение или простой объект; `mocker.patch` — подмена с настройкой поведения и проверкой взаимодействий; `mocker.spy(obj, "method")` — сохранить реальный вызов, наблюдая его.

## 9. Встроенные fixtures

| Fixture | API и применение |
|---|---|
| `tmp_path` | Уникальная временная директория теста, объект `pathlib.Path` |
| `tmp_path_factory` | Session-scoped фабрика; `mktemp("data")` |
| `capsys` | Перехват `sys.stdout` и `sys.stderr`; `readouterr().out/.err` |
| `capfd` | Перехват файловых дескрипторов 1 и 2, включая соответствующий native/subprocess output |
| `capsysbinary`, `capfdbinary` | Аналогичный перехват в bytes |
| `caplog` | `set_level()`, `records`, `text`, `messages`, `record_tuples` |
| `recwarn` | Записанные warnings; `pop(WarningClass)` |
| `monkeypatch` | Временные подмены |
| `request` | `param`, `node`, `config`, `fixturename`, `addfinalizer()` |
| `pytestconfig` | Объект конфигурации; `getoption()`, `getini()` |
| `cache` | JSON-совместимые данные между запусками: `get(key, default)`, `set(key, value)` |
| `doctest_namespace` | Добавление объектов в namespace doctest |

`capsys.readouterr()` получает текущий накопленный вывод и сбрасывает буфер перехвата. `caplog.at_level(logging.INFO)` меняет уровень логов в пределах with-блока.

## 10. Конфигурация и imports

Распространённый совместимый формат: `pyproject.toml`, секция `[tool.pytest.ini_options]`. Альтернативы: `pytest.ini` с секцией `[pytest]`, `setup.cfg` с `[tool:pytest]`.

```toml
[tool.pytest.ini_options]
minversion = "8.0"
testpaths = ["tests"]
python_files = ["test_*.py", "*_test.py"]
python_classes = ["Test*"]
python_functions = ["test_*"]
addopts = "-ra --strict-markers --strict-config"
markers = [
    "integration: tests with external services",
    "slow: expensive tests",
    "smoke: critical checks",
]
filterwarnings = ["error"]
log_cli = true
log_cli_level = "INFO"
xfail_strict = true
```

| Настройка | Значение |
|---|---|
| `testpaths` | Директории поиска при запуске без явного пути из rootdir |
| `python_files`, `python_classes`, `python_functions` | Правила collection |
| `addopts` | Постоянные CLI-аргументы |
| `markers` | Регистрация пользовательских маркеров |
| `filterwarnings` | Фильтры warnings; error превращает warnings в исключения |
| `log_cli`, `log_cli_level` | Live logging в терминале |
| `xfail_strict` | Строгий xfail по умолчанию |
| `minversion` | Минимальная версия pytest, не механизм установки |
| `pythonpath` | Пути, добавляемые в sys.path на время сессии |
| `norecursedirs` | Исключённые при рекурсивном обходе директории |

- `pytest -c path/to/pytest.ini` — выбрать конфигурацию явно; `-o key=value` — изменить отдельную опцию.
- `rootdir` задаёт основу Node IDs, кеша и поиска конфигурации; не добавляет путь в sys.path сам по себе.
- Pytest выбирает один конфигурационный файл, а не объединяет настройки всех найденных файлов.

| Import mode | Поведение |
|---|---|
| `--import-mode=prepend` | Добавляет нужный путь в начало sys.path; default |
| `--import-mode=append` | Добавляет путь в конец sys.path |
| `--import-mode=importlib` | Импортирует тестовые модули без модификации sys.path этим механизмом |

Вне пакетов при prepend/append имена тестовых модулей должны быть уникальны. В importlib mode тестовые модули не получают автоматической возможности импортировать друг друга. Для src-layout установить проект: `python -m pip install -e .`.

## 11. Async testing — pytest-asyncio

```bash
python -m pip install pytest-asyncio
```

```python
import pytest
import pytest_asyncio

@pytest_asyncio.fixture
async def client():
    async with make_client() as c:
        yield c

@pytest.mark.asyncio
async def test_client(client):
    assert await client.ping() == "pong"
```

| Механизм | Назначение |
|---|---|
| `@pytest.mark.asyncio` | Выполнение async-теста в event loop |
| `@pytest_asyncio.fixture` | Асинхронный setup и teardown |
| `asyncio_mode = "strict"` | Явный marker и async-fixture decorator; удобно при нескольких async-фреймворках |
| `asyncio_mode = "auto"` | Автоматически обрабатывать async-тесты и async fixtures; marker необязателен |
| `@pytest.mark.asyncio(loop_scope="module")` | Использовать loop модуля |
| `@pytest_asyncio.fixture(scope="module", loop_scope="module")` | Кеш fixture и loop на уровне модуля |

Fixture scope определяет срок жизни закешированного результата; loop_scope — срок жизни event loop. Loop scope должен быть не уже fixture scope. Для loop-bound объектов (пулы, клиенты) согласовывать loop теста и fixture. Asyncio-тесты по умолчанию не выполняются конкурентно только из-за async def.

## 12. Coverage — pytest-cov

```bash
python -m pip install pytest-cov
pytest --cov=myapp --cov-branch --cov-report=term-missing
pytest --cov=myapp --cov-report=html --cov-fail-under=80
```

| Опция | Назначение |
|---|---|
| `--cov=myapp` | Измерять покрытие указанного пакета |
| `--cov-branch` | Учитывать возможные переходы между строками |
| `--cov-report=term-missing` | Терминал + строки без покрытия |
| `--cov-report=html` | HTML-отчёт |
| `--cov-report=xml` | Машиночитаемый XML |
| `--cov-fail-under=N` | Сделать запуск неуспешным, если покрытие ниже N% |
| `--cov-config=path` | Явно указать конфигурацию coverage |

```toml
[tool.coverage.run]
branch = true
source = ["myapp"]
omit = ["*/migrations/*"]
```

Statement coverage — выполнялись ли инструкции. Branch coverage — проходили ли альтернативные ветви. Высокое coverage не гарантирует корректность assertions или охват всех комбинаций условий.

## 13. Параллелизм — pytest-xdist

```bash
python -m pip install pytest-xdist
pytest -n auto
pytest -n 4 --dist loadscope
```

| Опция | Назначение |
|---|---|
| `-n auto` | Выбрать количество worker-процессов автоматически |
| `-n 4` | Запустить четыре worker-процесса |
| `-n 0` | Отключить распределение |
| `--dist load` | Динамически распределять тесты между workers |
| `--dist loadscope` | Группировать функции по модулям, методы по классам |
| `--dist loadfile` | Группировать тесты по файлам |
| `--dist loadgroup` | Группировать по marker `xdist_group` |
| `--dist worksteal` | Перераспределять работу между workers |

- Workers — отдельные процессы, каждый выполняет собственный collection. Набор и порядок собранных тестов должны совпадать.
- Session-scoped fixture кешируется внутри worker, а не глобально между процессами.
- `worker_id` — идентификатор worker (fixture от xdist); использовать для уникального имени БД, файла или схемы.
- Разделять изменяемые ресурсы либо синхронизировать доступ. Параллелизм не должен зависеть от порядка тестов.

## 14. Hooks и расширения

| Hook | Когда и зачем |
|---|---|
| `pytest_addoption(parser)` | Добавить CLI-опции и ini-настройки |
| `pytest_configure(config)` | Инициализировать настройки и зарегистрировать расширения |
| `pytest_sessionstart(session)` | Перед collection и запуском тестов |
| `pytest_generate_tests(metafunc)` | Динамически создать параметры теста |
| `pytest_collection_modifyitems(config, items)` | Модифицировать собранные items: отбор, markers, порядок |
| `pytest_runtest_setup(item)` | Фаза setup |
| `pytest_runtest_call(item)` | Фаза выполнения теста |
| `pytest_runtest_teardown(item, nextitem)` | Фаза teardown |
| `pytest_runtest_makereport(item, call)` | Формирование отчёта для каждой фазы |
| `pytest_terminal_summary(terminalreporter)` | Добавить информацию в итоговый отчёт |
| `pytest_sessionfinish(session, exitstatus)` | Завершение сессии |

`parser.addoption("--env", default="test")` в pytest_addoption → `request.config.getoption("--env")` в fixture.

- Локальные hooks объявляются в `conftest.py`; переиспользуемые — в модулях-плагинах.
- `pytest_plugins = ["my_plugin"]` в корневом conftest — подключение модуля как плагина.
- `pytest -p my_plugin` / `pytest -p no:plugin_name` — включение / отключение.
- Установленные плагины с соответствующим entry point могут загружаться автоматически.
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` — отключить автоматическую загрузку внешних entry-point plugins.
- Реализуя hooks, соблюдать их сигнатуры; для расширения чужого результата использовать механизм hook wrappers.

## 15. Практические сценарии — Backend и Data Engineering

| Сценарий | Что тестировать | Инструмент |
|---|---|---|
| Доменная логика Python | Инварианты, edge cases, исключения | assert, parametrize, fixtures |
| SQLAlchemy Core | INSERT/UPDATE/SELECT, constraints, транзакции | Реальный PostgreSQL, Engine/Connection fixtures |
| SQLAlchemy ORM | Маппинг, relationships, flush/commit/rollback | Session fixture, реальный PostgreSQL |
| API | HTTP status, response schema, авторизация, side effects | Клиент приложения, test DB |
| Внешний HTTP | Таймауты, retry, ошибки, формат запроса | mocker, monkeypatch, HTTP transport mock |
| Pandas | Значения, index, columns, dtype, nulls | `pandas.testing.assert_frame_equal` |
| PySpark | Schema, rows, nulls, transformations | `pyspark.testing.assertDataFrameEqual`, `assertSchemaEqual` (Spark 3.5+) |
| ETL/ELT | Границы incremental load, дедупликация, идемпотентность, DQ | Маленькие fixture datasets, реальный target |
| Parquet | Round-trip чтение/запись, типы, schema evolution | tmp_path, PyArrow / Spark |
| AWS S3 | Путь, metadata, ошибки, операции с объектами | Mock/Stubber, Moto, либо отдельное тестовое окружение |
| Airflow | Импорт DAG, зависимости, логика task | DagBag, тестирование функций отдельно |
| dbt | Уникальность, not_null, relationships, бизнес-инварианты | dbt tests + pytest для окружающего Python-кода |

### Изоляция PostgreSQL + SQLAlchemy 2.x

- Session-scoped PostgreSQL через Testcontainers: один реальный временный экземпляр на тестовый процесс; требует Docker-совместимый runtime.
- Engine и схема создаются под общий тестовый lifecycle.
- Function-scoped Connection + внешняя транзакция; rollback после теста.
- Для ORM с внутренними commit использовать Session, привязанную к Connection, и `join_transaction_mode="create_savepoint"`.
- Не использовать production DSN; тесты к БД маркировать integration.

```python
from sqlalchemy.orm import Session

@pytest.fixture
def db_session(engine):
    with engine.connect() as conn:
        tx = conn.begin()
        try:
            with Session(bind=conn, join_transaction_mode="create_savepoint") as s:
                yield s
        finally:
            tx.rollback()
```

Предполагается, что fixture engine уже создала тестовую БД и схему. Rollback изолирует транзакционные изменения через данное соединение; не отменяет внешние side effects, изменения через другие committed connections или продвижение PostgreSQL sequences. Для таких сценариев нужны отдельная схема/БД и явный cleanup.

### Проверки data pipelines

- Исходные строки → ожидаемые строки: фильтрация, агрегирование, joins, преобразования типов.
- Schema: nullable, precision/scale, timestamp timezone, типы колонок.
- Пустые входы, NULL, дубликаты, невалидные строки, новые значения.
- Incremental: watermark, late arrivals, повторный batch, границы временного окна.
- Idempotency: повторить обработку одного batch и проверить отсутствие дубликатов.
- Failures: interruption, retry, частичная запись, rollback или безопасный повтор.
- Сравнение unordered-результатов после явной канонической сортировки; проверять порядок только если он входит в контракт.
- Для Spark не вызывать collect() на больших production datasets; fixture datasets должны быть небольшими.

## 16. Архитектура тестирования

| Тип теста | Что проверяет |
|---|---|
| Unit | Изолированную функцию/компонент |
| Integration | Совместную работу компонентов с реальной инфраструктурой |
| Contract | Соблюдение контракта между системами |
| E2E | Полный пользовательский или бизнес-сценарий |
| Smoke | Критические сценарии для быстрой проверки работоспособности |
| Regression | Защиту от повторного появления дефектов |

**AAA:** Arrange — подготовка; Act — действие; Assert — проверка. Fixtures выносят повторяющийся Arrange и cleanup.

| Test double | Роль |
|---|---|
| Dummy | Заполнитель, поведение не используется |
| Stub | Возвращает подготовленные ответы |
| Mock | Подменяет объект и позволяет проверять взаимодействия |
| Fake | Рабочая упрощённая реализация, например in-memory repository |
| Spy | Наблюдает реальные вызовы |

**Правила:**
- Независимость тестов, воспроизводимость, явные зависимости, очистка ресурсов.
- Контролировать время, случайность, сеть и состояние; не использовать sleep как механизм синхронизации.
- Тестировать observable behavior, а не каждую внутреннюю операцию.
- Не подменять сам объект тестирования; mock применять на границах.
- Не заменять PostgreSQL на SQLite в тестах специфического SQL PostgreSQL.
- Не ловить `Exception` вместо ожидаемого конкретного исключения.
- Flaky test — нестабильный результат при неизменном проверяемом коде; искать причину, rerun не устраняет дефект.
- При обнаружении дефекта — добавить воспроизводящий regression test.

## 17. Экосистема

| Пакет | Назначение |
|---|---|
| `pytest` | Core: runner, collection, fixtures, assertions, hooks |
| `pytest-mock` | mocker fixture, patch, spy |
| `pytest-asyncio` | Тестирование asyncio |
| `pytest-cov` | Интеграция с coverage.py |
| `pytest-xdist` | Параллельные worker-процессы |
| `pytest-timeout` | Ограничение времени тестов |
| `pytest-rerunfailures` | Повторные запуски упавших тестов |
| `pytest-benchmark` | Измерение производительности |
| `pytest-httpx` | Подмена HTTP-запросов HTTPX |
| `hypothesis` | Property-based testing, генерация и минимизация контрпримеров |
| `testcontainers` | Запуск реальных временных сервисов для integration tests |
| `pytest-django` | Fixtures и интеграция с Django |

## 18. Быстрый выбор инструмента

| Задача | Решение |
|---|---|
| Проверить множество входов | parametrize |
| Переиспользовать подготовку ресурса | fixture |
| Гарантировать освобождение ресурса | yield fixture / finalizer |
| Разделить unit и integration | custom markers, -m |
| Пропустить неподдерживаемый сценарий | skipif / importorskip |
| Зафиксировать известный дефект | strict xfail |
| Проверить конкретное исключение | raises |
| Подменить окружение | monkeypatch |
| Проверить вызов зависимости | mocker.patch + assert_called_* |
| Проверить сохранение файла | tmp_path |
| Проверить stdout или логирование | capsys / caplog |
| Найти медленные тесты | --durations |
| Ускорить независимые тесты | xdist |
| Проверить покрытие | pytest-cov |
| Протестировать async-код | pytest-asyncio |
| Протестировать интеграцию с БД | Testcontainers + fixtures |
| Генерировать случаи из свойства | Hypothesis |

---

## Документация

- [Pytest — getting started, how-to, reference](https://docs.pytest.org/en/stable/)
- [Pytest — fixtures reference](https://docs.pytest.org/en/stable/reference/fixtures.html)
- [Pytest — parametrization](https://docs.pytest.org/en/stable/how-to/parametrize.html)
- [Python — unittest.mock](https://docs.python.org/3/library/unittest.mock.html)
- [pytest-mock](https://pytest-mock.readthedocs.io/en/latest/)
- [pytest-asyncio](https://pytest-asyncio.readthedocs.io/en/stable/)
- [pytest-cov](https://pytest-cov.readthedocs.io/en/latest/)
- [pytest-xdist](https://pytest-xdist.readthedocs.io/en/stable/)
- [SQLAlchemy — joining a Session into an external transaction](https://docs.sqlalchemy.org/en/20/orm/session_transaction.html#joining-a-session-into-an-external-transaction-such-as-for-test-suites)
- [PySpark — testing](https://spark.apache.org/docs/latest/api/python/getting_started/testing_pyspark.html)

> [!note] Совместимость
> Справочник использует API современных версий pytest и расширений. Наличие отдельных параметров зависит от установленной версии и набора плагинов. Проверять `pytest --version`, `pytest --help` и зафиксированные зависимости проекта. Фрагменты кода с условными именами (connect, service, make_client, engine) — шаблоны интеграции, а не готовый самостоятельный проект.
