---
tags:
  - postgresql
  - sql
  - блокировки
  - конкурентность
---
# SELECT FOR UPDATE в PostgreSQL: режимы блокировок и подводные камни

## Часть 1. Режимы блокировки строк и политики ожидания

### 1.1 Потерянное обновление (lost update)

Паттерн **read-modify-write**: списание средств, счётчики, пересчёт рейтинга. На уровне изоляции `READ COMMITTED` (по умолчанию) никто не мешает другой транзакции изменить строку между твоими `SELECT` и `UPDATE`.

```sql
CREATE TABLE accounts (
    id      int PRIMARY KEY,
    balance int NOT NULL
);
INSERT INTO accounts VALUES (1, 100);
```

Две сессии списывают по 10. Ожидаем `80`, а получаем `90`:

| Сессия A | Сессия B |
|---|---|
| `BEGIN;` | `BEGIN;` |
| `SELECT balance FROM accounts WHERE id = 1;` → 100 | `SELECT balance FROM accounts WHERE id = 1;` → 100 |
| `UPDATE ... SET balance = 90;` | `UPDATE ... SET balance = 90;` |
| `COMMIT;` | `COMMIT;` → **итог 90, одно списание потеряно** |

С блокировкой вторая транзакция ждёт первую и читает уже `90`:

```sql
BEGIN;
SELECT balance FROM accounts WHERE id = 1 FOR UPDATE;  -- эксклюзивная блокировка строки
-- ... вычисления ...
UPDATE accounts SET balance = 90 WHERE id = 1;
COMMIT;  -- блокировка снята
```

#### Сначала спроси: а можно без блокировки?

Если чтение и запись сводятся к одному оператору — блокировка не нужна. Одиночный `UPDATE` атомарен: конкурирующий `UPDATE` подождёт и перечитает строку уже с чужими изменениями (PostgreSQL неявно берёт `FOR NO KEY UPDATE`).

```sql
UPDATE accounts
SET balance = balance - 10
WHERE id = 1 AND balance >= 10;   -- проверка инварианта прямо в WHERE
```

> [!tip] Когда `FOR UPDATE` оправдан
> Когда чтение и запись **не сводятся к одному оператору**: вычисления над несколькими строками, инвариант между таблицами, решение зависит от прочитанного и не укладывается в один `WHERE`. В остальных случаях лучше избегать явных блокировок.

---

### 1.2 FOR UPDATE vs FOR NO KEY UPDATE

| Режим | Блокирует чужие UPDATE/DELETE | Блокирует вставку дочерних строк по FK |
|---|---|---|
| `FOR UPDATE` | да | **да** (конфликтует с `FOR KEY SHARE`) |
| `FOR NO KEY UPDATE` | да | **нет** |

- `FOR UPDATE` — самый сильный режим, конфликтует со всеми остальными, включая `FOR KEY SHARE`, который PostgreSQL автоматически берёт при вставке записи в дочернюю таблицу по внешнему ключу.
- `FOR NO KEY UPDATE` PostgreSQL берёт неявно для обычного `UPDATE`, если не меняются колонки, входящие в уникальный индекс.

**Правило выбора:** `FOR UPDATE` — когда строку **удаляют** или **меняют ключевую колонку**; во всех остальных случаях хватает `FOR NO KEY UPDATE`. В production его встречают редко — скорее всего, из-за незнания.

```sql
CREATE TABLE users  (id int PRIMARY KEY);
CREATE TABLE orders (
    id      serial PRIMARY KEY,
    user_id int NOT NULL REFERENCES users(id)
);
INSERT INTO users VALUES (1);

-- Сессия A
BEGIN;
SELECT id FROM users WHERE id = 1 FOR UPDATE;          -- держим блокировку

-- Сессия B (параллельно)
INSERT INTO orders (user_id) VALUES (1);               -- ЖДЁТ, пока A не завершится!

-- Если в A взять FOR NO KEY UPDATE — INSERT в B проходит мгновенно.
```

> [!seealso] Почему FOR UPDATE чаще всего избыточен — [статья на Хабре](https://habr.com/ru/companies/tantor/articles/940066/).

- PostgreSQL устанавливает FOR UPDATE перед выполнением команды DELETE или перед командой UPDATE, которая изменяет значение в столбце, входящим в уникальный индекс, который не содержит выражений и не является частичным индексом;

- PostgreSQL устанавливает FOR NO KEY UPDATE перед всеми остальными UPDATE;

---

### 1.3 SKIP LOCKED: очередь на таблице

`SKIP LOCKED` пропускает строки, которые нельзя заблокировать сразу. Наивный «выбери первую pending-задачу с `FOR UPDATE`» заставит всех воркеров выбрать одну строку и ждать друг друга. С `SKIP LOCKED` каждый берёт свою.

```sql
CREATE TABLE tasks (
    id      serial PRIMARY KEY,
    payload text NOT NULL,
    status  text NOT NULL DEFAULT 'pending'
);
INSERT INTO tasks (payload) VALUES ('a'),('b'),('c'),('d'),('e'),('f');

-- «Взять следующую свободную задачу»
UPDATE tasks
SET status = 'processing'
WHERE id = (
    SELECT id
    FROM tasks
    WHERE status = 'pending'
    ORDER BY id
    LIMIT 1
    FOR UPDATE SKIP LOCKED
)
RETURNING id;
```

> [!warning] Падение воркера
> Статус меняется сразу и коммитится, поэтому, если воркер упал после коммита, задача останется в `processing`. Нужен механизм возврата в `pending` по таймауту.

Подходит для очередей на PostgreSQL (в т.ч. outbox) без дополнительной инфраструктуры, особенно при нескольких экземплярах приложения (например, в k8s).

---

### 1.4 NOWAIT и lock_timeout

По умолчанию `FOR UPDATE` ждёт **бесконечно**: зависшая транзакция держит и твою транзакцию, и соединение из пула.

| Способ | Поведение | Ошибка |
|---|---|---|
| `FOR UPDATE NOWAIT` | не ждёт вообще, падает сразу | `55P03` lock_not_available |
| `SET LOCAL lock_timeout = '300ms'` | ждёт не дольше заданного | `55P03` lock_not_available |

```sql
CREATE TABLE invoices (id int PRIMARY KEY, status text NOT NULL);
INSERT INTO invoices VALUES (1, 'open');

-- NOWAIT
BEGIN;
SELECT status FROM invoices WHERE id = 1 FOR UPDATE NOWAIT;
-- ERROR: could not obtain lock on row in relation "invoices" (SQLSTATE 55P03)

-- lock_timeout (SET LOCAL действует до конца транзакции, чужие сессии не трогает)
BEGIN;
SET LOCAL lock_timeout = '300ms';
SELECT status FROM invoices WHERE id = 1 FOR UPDATE;
-- через 300ms: ERROR ... (SQLSTATE 55P03)
```

> [!important] Почему недостаточно таймаута на стороне клиента
> Клиентский таймаут (в Go — `context.WithTimeout`) не поможет при аварии клиента: при обрыве сети/отключении питания сервер может не заметить разрыв и транзакция продолжит держать блокировку до TCP keepalive (может быть часы), `idle_in_transaction_session_timeout` или `transaction_timeout` (если настроены). `lock_timeout` работает **на стороне БД** и не зависит от клиента.

---

## Часть 2. Подводные камни

### 2.1 Дедлоки: порядок блокировок и retry

Дедлок — цикл ожидания между транзакциями. PostgreSQL обнаруживает его и убивает одну из транзакций с ошибкой `40P01`.

```sql
CREATE TABLE accounts (id int PRIMARY KEY, balance int NOT NULL);
INSERT INTO accounts VALUES (1, 100), (2, 100);

-- Сессия A: перевод 1 → 2                    -- Сессия B: перевод 2 → 1
BEGIN;                                        BEGIN;
SELECT ... WHERE id = 1 FOR UPDATE;           SELECT ... WHERE id = 2 FOR UPDATE;
SELECT ... WHERE id = 2 FOR UPDATE;-- ждёт B
                                              SELECT ... WHERE id = 1 FOR UPDATE; -- ждёт A → цикл
-- ERROR: deadlock detected (SQLSTATE 40P01) — одна из транзакций убита
```

**Решения:**
1. **Единый порядок блокировок** (например, по возрастанию `id`).
2. **Retry** на `40P01`.

> [!warning] Тонкость
> Сортируются только **блокировки**. Списание/зачисление идёт по исходному направлению перевода. Если переприсвоить `from_id`/`to_id` — оба перевода пойдут в одном направлении.

```python
def transfer(from_id: int, to_id: int, amount: int = 10, ordered: bool = True):
    with psycopg.connect(DSN) as conn:
        first, second = from_id, to_id
        if ordered and first > second:
            first, second = second, first          # порядок ТОЛЬКО для блокировок

        conn.execute("SELECT id FROM accounts WHERE id = %s FOR UPDATE", (first,))
        time.sleep(0.08)                           # между блокировками проходит время
        conn.execute("SELECT id FROM accounts WHERE id = %s FOR UPDATE", (second,))

        conn.execute(
            "UPDATE accounts SET balance = balance - %s WHERE id = %s", (amount, from_id)
        )
        conn.execute(
            "UPDATE accounts SET balance = balance + %s WHERE id = %s", (amount, to_id)
        )


def with_retry(fn, attempts: int = 3):
    for attempt in range(1, attempts + 1):
        try:
            return fn()
        except errors.DeadlockDetected:            # SQLSTATE 40P01
            if attempt == attempts:
                raise
            print(f"40P01, повтор {attempt}")
            time.sleep(0.05)


# 1) без порядка: одна транзакция гибнет с DeadlockDetected
# run_parallel(lambda: transfer(1, 2, ordered=False), lambda: transfer(2, 1, ordered=False))

# 2) без порядка, но с retry — оба перевода доезжают
run_parallel(
    lambda: with_retry(lambda: transfer(1, 2, ordered=False)),
    lambda: with_retry(lambda: transfer(2, 1, ordered=False)),
)

# 3) с порядком по id — дедлока нет вообще
run_parallel(lambda: transfer(1, 2), lambda: transfer(2, 1))
```

---

### 2.2 «Проверь, потом вставь»: FOR UPDATE не поможет

Задача антифрода: **не больше одного платежа пользователя за последние 60 секунд.** Наивно: `SELECT count(*)` → если 0, то `INSERT`. Две транзакции одновременно видят 0 и обе вставляют. `FOR UPDATE` бессилен — **блокировать нечего, строки ещё нет**.

```sql
CREATE TABLE payments (
    id         serial PRIMARY KEY,
    user_id    int       NOT NULL,
    created_at timestamp NOT NULL DEFAULT now()
);
```

```python
COUNT_SQL = (
    "SELECT count(*) FROM payments "
    "WHERE user_id = %s AND created_at > now()::timestamp - interval '60 seconds'"
)


def pay_broken(user_id: int):
    with psycopg.connect(DSN) as conn:
        (n,) = conn.execute(COUNT_SQL, (user_id,)).fetchone()
        if n > 0:
            return
        time.sleep(0.1)  # обе транзакции успевают пройти проверку
        conn.execute("INSERT INTO payments (user_id) VALUES (%s)", (user_id,))
# два параллельных вызова → 2 платежа за 60 секунд
```

#### Решение 1. Уникальный индекс + ON CONFLICT

```sql
CREATE UNIQUE INDEX payments_one_per_minute
ON payments (user_id, date_trunc('minute', created_at));

INSERT INTO payments (user_id) VALUES (1)
ON CONFLICT DO NOTHING;
```

> [!warning] Ограничение
> Предикат частичного индекса обязан быть `IMMUTABLE`, `now()` использовать нельзя (ошибка `42P17`). **Скользящее окно в 60 секунд индексом не выразить** — только фиксированный интервал «один платёж в календарную минуту».

```python
def pay_unique_index(user_id: int):
    with psycopg.connect(DSN) as conn:
        conn.execute(
            "INSERT INTO payments (user_id) VALUES (%s) ON CONFLICT DO NOTHING",
            (user_id,),
        )
```

#### Решение 2. Advisory lock

Блокируем не строку, а **ключ** (например, `user_id`). Лок снимается автоматически при `COMMIT`/`ROLLBACK`.

```sql
BEGIN;
SELECT pg_advisory_xact_lock(42);   -- 42 = user_id
-- проверка count(*) → INSERT
COMMIT;                              -- лок снят
```

```python
def pay_with_advisory_lock(user_id: int):
    with psycopg.connect(DSN) as conn:
        conn.execute("SELECT pg_advisory_xact_lock(%s)", (user_id,))
        (n,) = conn.execute(COUNT_SQL, (user_id,)).fetchone()
        if n > 0:
            return
        conn.execute("INSERT INTO payments (user_id) VALUES (%s)", (user_id,))
```

Вторая транзакция ждёт на самом advisory-локе, поэтому её `count(*)` гарантированно видит результат чужого коммита. Подробнее — [[Advisory locks]]

---

### 2.3 Длинные транзакции — зло

Если между `SELECT ... FOR UPDATE` и `COMMIT` приложение ходит во внешний HTTP-сервис, шлёт письмо или ждёт пользователя — строка заблокирована всё это время.

Последствия:
- блокировка строки глобальна — ждут все, кому нужна эта строка;
- растёт очередь → растёт число активных соединений → исчерпывается пул;
- исчерпание пула → таймауты и 500 → **каскадная деградация**;
- повышается вероятность дедлока.

```python
import requests

GATEWAY = "https://antifraud.example/check"


# ПЛОХО: строка заблокирована всё время запроса во внешний сервис
def charge_bad():
    with psycopg.connect(DSN) as conn:
        conn.execute("SELECT id FROM accounts WHERE id = 1 FOR UPDATE")
        requests.get(GATEWAY, timeout=5)        # сеть внутри транзакции!
        conn.execute("UPDATE accounts SET balance = balance - 1 WHERE id = 1")


# ХОРОШО: сначала внешний мир, потом короткая транзакция
def charge_good():
    requests.get(GATEWAY, timeout=5)
    with psycopg.connect(DSN) as conn:
        conn.execute("SELECT id FROM accounts WHERE id = 1 FOR UPDATE")
        conn.execute("UPDATE accounts SET balance = balance - 1 WHERE id = 1")
```

> [!tip] Правило
> Внутри транзакции с блокировкой — только короткие вычисления и быстрые запросы к БД. Всё долгое — **до `BEGIN` или после `COMMIT`**.

---

### 2.4 ORDER BY + LIMIT + FOR UPDATE: сортировка до блокировки

На `READ COMMITTED` сортировка применяется **до** блокировки строк. Если строка ждёт блокировку, а её ключ сортировки за это время изменила другая транзакция, PostgreSQL перечитывает **только эту строку**, но не пересортировывает результат. Итог: актуальное значение, но позиция по старому снимку.

```sql
CREATE TABLE jobs (name text PRIMARY KEY, priority int NOT NULL);
INSERT INTO jobs VALUES ('A', 1), ('B', 2), ('C', 3);
CREATE INDEX jobs_priority_idx ON jobs (priority DESC);
```

Сценарий:

| Шаг | T1 | T2 |
|---|---|---|
| 1 | `SELECT ... WHERE name='C' FOR UPDATE;` | |
| 2 | | `SELECT name, priority FROM jobs ORDER BY priority DESC LIMIT 2 FOR UPDATE;` — упирается в `C`, ждёт |
| 3 | `UPDATE jobs SET priority = 0 WHERE name='C'; COMMIT;` | |
| 4 | | получает `[(C,0), (B,2)]` — **неверно**, должно быть `[(B,2), (A,1)]` |

**Обходной путь** — `FOR UPDATE` во вложенном запросе, сортировка снаружи:

```sql
SELECT * FROM (
    SELECT name, priority FROM jobs FOR UPDATE
) ss
ORDER BY priority DESC
LIMIT 2;
```

> [!warning] Цена обходного пути
> Такой запрос блокирует **все** строки таблицы, а не две: во внутреннем запросе нет `WHERE`/`LIMIT`. На больших таблицах дорого — применять осознанно.

На `REPEATABLE READ` / `SERIALIZABLE` вместо нарушения порядка будет ошибка сериализации `40001`.

---
### Диагностика блокировок

```sql
-- Кто кого блокирует
SELECT
    a.pid,
    a.state,
    a.wait_event_type,
    a.wait_event,
    pg_blocking_pids(a.pid) AS blocked_by,
    left(a.query, 80)       AS query
FROM pg_stat_activity a
WHERE cardinality(pg_blocking_pids(a.pid)) > 0;

-- Текущие блокировки
SELECT locktype, relation::regclass, mode, granted, pid
FROM pg_locks
WHERE NOT granted OR locktype = 'advisory';
```

## Коды ошибок (шпаргалка)

| SQLSTATE | Класс в psycopg 3 | Когда |
|---|---|---|
| `55P03` | `errors.LockNotAvailable` | `NOWAIT` или `lock_timeout` |
| `40P01` | `errors.DeadlockDetected` | дедлок |
| `40001` | `errors.SerializationFailure` | конфликт на `REPEATABLE READ` / `SERIALIZABLE` |
| `42P17` | `errors.InvalidObjectDefinition` | не-IMMUTABLE предикат в индексе |

## Связанные темы
- [[Advisory locks]]