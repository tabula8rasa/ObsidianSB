---
title: SQLAlchemy — Session
aliases:
  - Session
  - SQLAlchemy ORM Session
tags:
  - python
  - sqlalchemy
  - orm
  - postgresql
  - transactions
---
# SQLAlchemy — Session

> [!abstract] Определение
> `Session` — объект SQLAlchemy ORM, который управляет жизненным циклом ORM-объектов, отслеживает изменения их состояния и синхронизирует эти изменения с базой данных в рамках транзакций.

Session не является самой базой данных, физическим подключением, курсором или SQL-транзакцией. Это уровень управления ORM поверх SQLAlchemy Core.

## 1. Место Session в архитектуре

```mermaid
flowchart TD
    A["Python-объекты: Account, Payment, Transfer"] --> B[Session]
    B --> C["Identity Map + Unit of Work"]
    C --> D["SQLAlchemy Core: SQL expressions"]
    D --> E["Engine / Connection / Dialect"]
    E --> F["DBAPI: psycopg"]
    F --> G["PostgreSQL: MVCC, WAL, locks, storage"]
```

| Сущность | Ответственность |
| --- | --- |
| `Mapper` | Связывает Python-класс с таблицей |
| `Session` | Отслеживает объекты и управляет ORM-транзакциями |
| `Engine` | Управляет пулом подключений и взаимодействием с драйвером |
| `Connection` | Выполняет SQL через полученное подключение |
| PostgreSQL | Выполняет запросы, обеспечивает ограничения, блокировки, транзакции и хранение данных |

## 2. Создание Session

```python
from sqlalchemy.orm import Session
from bank.db import engine

session = Session(engine)
```

- `Session(engine)` создаёт Python-объект с привязкой к Engine.
- Само создание Session не требует немедленного получения физического подключения.
- SQLAlchemy получает подключение при первой операции, требующей обращения к базе.
- Session может последовательно управлять несколькими транзакциями, но одну Session нельзя одновременно использовать в нескольких потоках.

### Контекстный менеджер

```python
with Session(engine) as session:
    ...
```

При выходе вызывается `close()`: ORM-объекты отсоединяются, незавершённая транзакция откатывается, занятое подключение возвращается в пул.

> [!warning]
> Сам по себе `with Session(engine)` не выполняет автоматический COMMIT. Для этого необходим `session.commit()` или транзакционный контекст.

## 3. Identity Map

Identity Map — структура, связывающая идентичность строки базы данных с её ORM-экземпляром внутри конкретной Session.

```python
from bank.models import Account  # замени путь, если модели в другом модуле

with Session(engine) as session:
    a = session.get(Account, 1)
    b = session.get(Account, 1)

    assert a is not None
    print(a is b)  # True
    print(session.identity_map)
```

В типовом случае первый `get()` выполняет SQL:

```sql
SELECT id, owner, balance
FROM accounts
WHERE id = 1;
```

Второй `get()` использует уже загруженный неистёкший объект из Identity Map.

Ключ Identity Map включает класс/маппер, кортеж значений первичного ключа и дополнительный identity token (для обычного случая — `None`).

```python
from sqlalchemy import inspect

print(inspect(a).identity)      # (1,)
print(inspect(a).identity_key)  # (Account, (1,), None)
```

- В другой Session для той же строки создаётся другой Python-экземпляр.
- Identity Map не является универсальным кешем SQL-запросов: `select(Account).where(...)` выполняет запрос к базе, даже если объект уже загружен.
- Уже загруженные атрибуты не обновляются автоматически при каждом запросе; для принудительного обновления нужны `refresh()`, `expire()` или `populate_existing`.
- Чистые persistent-объекты Session хранит через слабые ссылки; это не долговечный кеш.

## 4. Unit of Work

Unit of Work — механизм накопления изменений ORM-объектов и вычисления SQL-операций при `flush()`.

```python
with Session(engine) as session:
    account = Account(owner="Ivan", balance=1000)

    session.add(account)

    print(session.new)     # новые объекты
    print(session.dirty)   # объекты с зарегистрированными изменениями
    print(session.deleted) # объекты, помеченные на удаление

    session.flush()        # INSERT
    print(account.id)      # полученный идентификатор

    account.balance = 1500

    print(account in session.dirty)  # True
    session.commit()                 # UPDATE, затем COMMIT
```

### Как регистрируется изменение

`Account.balance` является `InstrumentedAttribute` — дескриптором SQLAlchemy. Присваивание значения экземпляру проходит через ORM-инструментарий и сохраняет историю изменения в `InstanceState`.

```python
with Session(engine) as session:
    account = session.get(Account, 1)
    assert account is not None
    account.balance += 500

    state = inspect(account)

    print(state.attrs.balance.history)
    print(session.is_modified(account))
```

`session.dirty` отражает зарегистрированные изменения; наличие объекта в этой коллекции не гарантирует, что ORM сформирует UPDATE, если итоговое значение не изменилось.

## 5. Жизненный цикл ORM-объекта

```mermaid
stateDiagram-v2
    [*] --> Transient: Account(...)
    Transient --> Pending: add()
    Pending --> Persistent: flush / INSERT
    Persistent --> Persistent: flush / UPDATE
    Persistent --> Deleted: delete + flush
    Deleted --> Detached: commit
    Deleted --> Persistent: rollback
    Persistent --> Detached: close / expunge
    Pending --> Transient: rollback
    Detached --> Persistent: add
```

| Состояние | Значение |
| --- | --- |
| Transient | Новый Python-объект вне Session, без ORM-идентичности |
| Pending | Добавлен в Session, INSERT ещё не выполнен |
| Persistent | Связан с Session и имеет ORM-идентичность строки |
| Deleted | DELETE уже выполнен при flush, исход транзакции ещё не зафиксирован |
| Detached | Имеет ORM-идентичность, но больше не связан с Session |

```python
account = Account(owner="Lab", balance=1000)

print(inspect(account).transient)  # True

with Session(engine) as session:
    session.add(account)
    print(inspect(account).pending)  # True

    session.flush()
    print(inspect(account).persistent)  # True

    session.commit()
    print(inspect(account).persistent)  # True

print(inspect(account).detached)  # True
```

## 6. Flush vs Commit vs Rollback

| Метод | Что делает |
| --- | --- |
| `add(obj)` | Регистрирует новый объект, не обязан отправлять INSERT |
| `flush()` | Отправляет накопленные INSERT/UPDATE/DELETE в текущую транзакцию |
| `commit()` | Выполняет flush и фиксирует транзакцию |
| `rollback()` | Откатывает незавершённую транзакцию и корректирует состояние ORM |
| `close()` | Отсоединяет объекты и освобождает ресурсы Session |

```mermaid
sequenceDiagram
    participant P as Python
    participant S as Session
    participant DB as PostgreSQL
    P->>S: add(account)
    Note over S: Pending
    P->>S: flush()
    S->>DB: BEGIN (при начале работы с БД)
    S->>DB: INSERT ... RETURNING id
    DB-->>S: id
    Note over DB: Изменение ещё не зафиксировано
    P->>S: commit()
    S->>DB: COMMIT
```

> [!important]
> Flush изменяет данные в текущей транзакции, но не фиксирует их. Другая транзакция PostgreSQL не увидит незакоммиченную вставку обычным SELECT.

### Autoflush

С настройками SQLAlchemy по умолчанию ORM может выполнить flush перед ORM-запросом.

```python
from sqlalchemy import select

with Session(engine) as session:
    account = Account(owner="Autoflush lab", balance=100)

    session.add(account)

    # INSERT выполнится перед SELECT
    result = session.scalars(
        select(Account).where(Account.owner == "Autoflush lab")
    ).all()

    session.rollback()
```

При необходимости временно отключить autoflush:

```python
with session.no_autoflush:
    ...
```

Это не отключает обязательный flush при commit.

### Ошибка при flush

Если SQL вызывает нарушение CHECK, UNIQUE, FK или другого ограничения, flush завершается исключением. Для продолжения работы с той же Session после неудачного flush необходимо вызвать `session.rollback()`.

```python
from sqlalchemy.exc import IntegrityError

with Session(engine) as session:
    session.add(Account(owner="Invalid", balance=-1))
    try:
        session.flush()
    except IntegrityError:
        session.rollback()
```

## 7. Управление транзакциями

Session поддерживает autobegin: логическая ORM-транзакция начинается автоматически при операции, которая её требует. Подключение и транзакция PostgreSQL привлекаются при работе с базой.

### Явный commit

```python
with Session(engine) as session:
    session.add(Account(owner="Ivan", balance=1000))
    session.commit()
```

### Транзакционный контекст

```python
from sqlalchemy.orm import sessionmaker

SessionLocal = sessionmaker(bind=engine)

with SessionLocal.begin() as session:
    session.add(Account(owner="Ivan", balance=1000))
```

- Нормальный выход: flush и COMMIT.
- Исключение: ROLLBACK.
- После выхода: закрытие Session.

Эквивалент с уже созданной Session:

```python
with SessionLocal() as session:
    with session.begin():
        session.add(Account(owner="Ivan", balance=1000))
```

### Проверка активной транзакции

```python
with Session(engine) as session:
    print(session.in_transaction())  # False

    session.execute(select(Account.id)).all()

    print(session.in_transaction())  # True
    session.rollback()

    print(session.in_transaction())  # False
```

## 8. Чтение, обновление и удаление

```python
with SessionLocal.begin() as session:
    # CREATE
    account = Account(owner="CRUD lab", balance=1000)
    session.add(account)
    session.flush()

    # READ
    same_account = session.get(Account, account.id)
    assert same_account is account

    # UPDATE
    account.owner = "Updated"

    # DELETE
    session.delete(account)
```

Для получения списка ORM-объектов:

```python
with Session(engine) as session:
    stmt = select(Account).where(Account.balance > 0)
    accounts = session.scalars(stmt).all()

    for account in accounts:
        print(account.id, account.balance)
```

`session.execute(stmt)` возвращает Result со строками; `session.scalars(stmt)` извлекает первый элемент каждой результирующей строки. В данном запросе это экземпляр Account.

## 9. Expiration, Refresh и Detached

После COMMIT атрибуты ORM-объектов по умолчанию помечаются как устаревшие (`expire_on_commit=True`). При следующем обращении Session может выполнить SELECT для повторной загрузки данных.

```python
with Session(engine) as session:
    account = session.get(Account, 1)
    assert account is not None

    session.expire(account)
    print(account.balance)  # загрузка истёкшего атрибута

    session.refresh(account)  # немедленный SELECT
```

Вне Session отсоединённый экземпляр не может самостоятельно дозагрузить истёкшие или незагруженные атрибуты. Попытка такого доступа вызывает `DetachedInstanceError`.

Чтобы вернуть данные за границы сессии, можно извлечь нужные значения внутри блока. Настройка `expire_on_commit=False` отключает истечение после commit, но не гарантирует актуальность данных и не предотвращает все случаи ленивой загрузки.

## 10. Session не заменяет блокировки PostgreSQL

ORM не делает операцию `account.balance -= amount` безопасной при конкурентных изменениях сама по себе. Две транзакции могут прочитать одинаковый исходный баланс.

Перевод средств с блокировкой строк:

```python
from sqlalchemy import select
from bank.models import Account, Transfer
from bank.rules import BankError, check_transfer

def transfer(from_id: int, to_id: int, amount: int) -> None:
    check_transfer(from_id, to_id, amount)

    with SessionLocal.begin() as session:
        rows = session.scalars(
            select(Account)
            .where(Account.id.in_([from_id, to_id]))
            .order_by(Account.id)
            .with_for_update()
        ).all()

        accounts = {account.id: account for account in rows}

        if len(accounts) != 2 or accounts[from_id].balance < amount:
            raise BankError("account missing or insufficient funds")

        accounts[from_id].balance -= amount
        accounts[to_id].balance += amount

        session.add(Transfer(
            from_id=from_id,
            to_id=to_id,
            amount=amount,
        ))
```

- `SELECT ... FOR UPDATE` блокирует найденные строки в PostgreSQL.
- Согласованный порядок блокировок снижает риск deadlock между переводами.
- Unit of Work обнаруживает изменения двух Account и новый Transfer.
- При выходе из контекста выполняются flush и COMMIT.
- При исключении незавершённые изменения откатываются.

Для этой реализации предполагаются обычная транзакция PostgreSQL с READ COMMITTED, существующие таблицы и проверка положительной суммы и различия идентификаторов в `check_transfer()`. В production также потребуются обработка повторных запросов, ошибок конкурентного доступа и правила повторного выполнения транзакций.

## 11. Практический эксперимент: увидеть реальные SQL-запросы

Включи логирование:

```python
engine.echo = True

with Session(engine) as session:
    account = Account(owner="Session experiment", balance=1000)
    print("Before add:", inspect(account).transient)

    session.add(account)
    print("After add:", inspect(account).pending)

    session.flush()
    print("After flush:", inspect(account).persistent, account.id)

    account.balance = 1500
    print("Dirty:", account in session.dirty)

    session.flush()
    session.rollback()
```

Ожидаемая последовательность SQL по смыслу:

```sql
BEGIN;
INSERT INTO accounts (owner, balance)
VALUES ('Session experiment', 1000) RETURNING id;
UPDATE accounts SET balance = 1500 WHERE id = ...;
ROLLBACK;
```

Фактические параметры и формат SQL зависят от драйвера и диалекта. После ROLLBACK строка не сохранится, но значение последовательности PostgreSQL, использованное для id, не откатится.

## 12. Ключевые правила

- Engine создаётся один раз на приложение; Session — на отдельную единицу работы.
- Не разделять одну Session между параллельными потоками; для async — отдельная AsyncSession на каждую конкурентную задачу.
- Не держать транзакцию открытой при ожидании пользовательского ввода.
- Явно определять границу COMMIT/ROLLBACK.
- Не путать flush с commit.
- Не путать Identity Map с Redis или кешем запросов.
- Не рассчитывать на Session как на механизм защиты от конкурентных изменений.

> [!summary]
> Session = Identity Map + Unit of Work + управление ORM-транзакцией и жизненным циклом объектов.
>
> SQLAlchemy формирует SQL и передаёт его драйверу. Сами блокировки, MVCC, WAL, ограничения и фиксация данных остаются ответственностью PostgreSQL.

## Источники

- [SQLAlchemy 2.0 — Session Basics](https://docs.sqlalchemy.org/en/20/orm/session_basics.html)
- [SQLAlchemy 2.0 — State Management](https://docs.sqlalchemy.org/en/20/orm/session_state_management.html)
- [SQLAlchemy 2.0 — Transactions and Connection Management](https://docs.sqlalchemy.org/en/20/orm/session_transaction.html)
- [SQLAlchemy 2.0 — Session API](https://docs.sqlalchemy.org/en/20/orm/session_api.html)
- [PostgreSQL 16 — Explicit Locking](https://www.postgresql.org/docs/16/explicit-locking.html)
