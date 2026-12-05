---
title: PostgreSQL — SELECT FOR UPDATE и блокировки строк
aliases:
  - SELECT FOR UPDATE
  - Пессимистические блокировки PostgreSQL
tags:
  - postgresql
  - sql
  - backend
  - concurrency
  - transactions
source: "https://habr.com/ru/articles/1112922/"
author: Арсений Челабов
---

# PostgreSQL — SELECT FOR UPDATE и блокировки строк

Источник: [статья на Хабре](https://habr.com/ru/articles/1112922/).

Связанные заметки: [[PostgreSQL]], [[Транзакции]], [[MVCC]], [[Уровни изоляции транзакций]], [[SQLAlchemy Core]], [[Connection Pool]].

> [!abstract] Главная мысль
> Предпочитай атомарный `UPDATE`. Явная блокировка нужна, когда бизнес-решение требует нескольких запросов. Удерживай её до завершения короткой транзакции.

## 1. Режимы блокировок и ожидание

### 1.1. Lost update

При `READ COMMITTED` два клиента читают баланс 100, вычитают 10 и записывают 90. Правильный итог — 80. Решение: блокировать чтение либо выполнять вычисление непосредственно в `UPDATE`.

### 1.2. FOR UPDATE и FOR NO KEY UPDATE

| Режим | Назначение |
|---|---|
| `FOR UPDATE` | Удаление, изменение ключа; конфликтует с `FOR KEY SHARE`. |
| `FOR NO KEY UPDATE` | Изменение неключевых полей; совместим с `FOR KEY SHARE` при проверке FK. |

### 1.3. SKIP LOCKED

Воркеры пропускают занятые строки очереди. Полученную задачу переводят в `processing`; после сбоя нужен механизм восстановления.

### 1.4. NOWAIT и lock_timeout

| Механизм | Поведение |
|---|---|
| Обычная блокировка | Ждёт освобождения. |
| `NOWAIT` | Немедленный отказ при конфликте строк. |
| `SKIP LOCKED` | Пропуск занятых строк. |
| `lock_timeout` | Ограниченное ожидание блокировки. |

## 2. Подводные камни

### 2.1. Deadlock

Цикл ожидания: одна транзакция удерживает A и запрашивает B, другая — наоборот. Блокировать ресурсы в едином порядке; повторять прерванную транзакцию целиком.

### 2.2. Check-then-insert

Несуществующую строку нельзя заблокировать. Использовать уникальность либо `pg_advisory_xact_lock` по бизнес-ключу. Минутные интервалы не эквивалентны скользящему окну 60 секунд.

### 2.3. Длинные транзакции

Внешний HTTP-вызов под блокировкой увеличивает очередь и расход соединений. Сетевые операции выносить за границы транзакции.

### 2.4. ORDER BY + LIMIT + FOR UPDATE

При `READ COMMITTED` изменение приоритета во время ожидания нарушает исходную сортировку. Блокировка во вложенном запросе перед внешней сортировкой исправляет порядок ценой большего числа заблокированных строк.

## 3. SQLSTATE

| Код | Значение |
|---|---|
| `55P03` | Блокировка недоступна (`NOWAIT`, `lock_timeout`). |
| `40P01` | Deadlock. |
| `40001` | Ошибка сериализации. |

## 4. Практика: бронирование билетов

> [!note] Дополнение к статье
> Ниже — самостоятельные примеры на SQL и Python (SQLAlchemy Core), адаптированные к задаче бронирования. В оригинальной статье примеры написаны на Go.

Схема для примеров: `seats(id, booked)`, `bookings(id, seat_id, customer)`. Предполагается, что `seats.id` — первичный ключ, `booked` — `BOOLEAN NOT NULL`, `bookings.id` генерируется базой, `bookings.seat_id` — внешний ключ, а покупка изменяет обе таблицы в одной транзакции. Имена параметров в примерах Python соответствуют синтаксису `sqlalchemy.text()`.

### 4.1. Атомарная покупка

```sql
UPDATE seats
SET booked = TRUE
WHERE id = 1 AND booked = FALSE
RETURNING id;
```

При двух покупателях одного свободного места (оба успешно получают соединение, `READ COMMITTED`, первая транзакция коммитится):

| Шаг | Покупатель A | Покупатель B |
|---|---|---|
| 1 | UPDATE возвращает id | — |
| 2 | Удерживает блокировку | UPDATE ждёт |
| 3 | COMMIT | Повторная проверка WHERE |
| 4 | Билет куплен | 0 строк, покупка отклонена |

Если A откатывается, B получает возможность купить билет. Ноль строк также может означать, что места с таким ID нет.

### 4.2. Покупка через два запроса

```sql
BEGIN;
SELECT booked FROM seats WHERE id = 1 FOR NO KEY UPDATE;
-- Приложение проверяет наличие строки и booked.
-- Только если место свободно:
UPDATE seats SET booked = TRUE WHERE id = 1;
INSERT INTO bookings (seat_id, customer) VALUES (1, 'Alice');
COMMIT;
```

Если место занято или отсутствует, выполняется `ROLLBACK` вместо записи. Нельзя делать `COMMIT` между проверкой и изменением: это освобождает блокировку раньше времени.

Варианты запроса на чтение:

```sql
SELECT booked FROM seats WHERE id = 1 FOR UPDATE;
SELECT booked FROM seats WHERE id = 1 FOR NO KEY UPDATE;
SELECT booked FROM seats WHERE id = 1 FOR UPDATE NOWAIT;
SELECT booked FROM seats WHERE id = 1 FOR UPDATE SKIP LOCKED;
```

Для конкретного выбранного места пустой результат `SKIP LOCKED` сам по себе не отличает отсутствующую строку от заблокированной.

### 4.3. Ограниченное ожидание

```sql
BEGIN;
SET LOCAL lock_timeout = '500ms';
SELECT booked FROM seats WHERE id = 1 FOR NO KEY UPDATE;
-- Проверка и покупка.
COMMIT;
```

500 мс — заданный предел ожидания отдельной попытки получения блокировки, а не дедлайн всей транзакции.

### 4.4. SQLAlchemy Core: без Session

```python
from sqlalchemy import text


def buy(engine, seat_id: int, customer: str):
    with engine.begin() as conn:
        seat = conn.execute(
            text("""
                UPDATE seats SET booked = TRUE
                WHERE id = :id AND booked = FALSE
                RETURNING id
            """),
            {"id": seat_id},
        ).scalar_one_or_none()

        if seat is None:
            return None

        return conn.execute(
            text("""
                INSERT INTO bookings (seat_id, customer)
                VALUES (:id, :customer)
                RETURNING id
            """),
            {"id": seat, "customer": customer},
        ).scalar_one()
```

- Один `Connection` на операцию.
- Выход из `engine.begin()` без исключения фиксирует транзакцию; исключение приводит к откату.
- Если вставка брони не удаётся, флаг `booked` также откатывается.

### 4.5. Наблюдение за ожиданием

Выполнить через отдельное соединение:

```sql
SELECT pid, state, wait_event_type, wait_event,
       pg_blocking_pids(pid) AS blockers, query
FROM pg_stat_activity
WHERE datname = current_database()
  AND pid <> pg_backend_pid();
```

## 5. Чек-лист для проекта Ticket Core Lab

- [ ] Запустить двух покупателей на одно место; убедиться, что куплен один билет.
- [ ] Воспроизвести ожидание с `FOR UPDATE` и `FOR NO KEY UPDATE`.
- [ ] Проверить отказ `NOWAIT` и превышение `lock_timeout`.
- [ ] Проверить пропуск строки с `SKIP LOCKED`.
- [ ] Искусственно вызвать ошибку вставки брони и проверить откат статуса места.
- [ ] Проверить блокирующий PID через отдельное соединение.
- [ ] Не смешивать таймаут ожидания соединения из пула и таймаут блокировки в PostgreSQL.

## Ссылки

- [Оригинальная статья](https://habr.com/ru/articles/1112922/)
