---
title: Two-Phase Commit — двухфазный коммит
created: 2026-07-12
tags:
  - architecture
  - distributed-systems
  - transactions
  - two-phase-commit
  - 2pc
  - backend
  - interview
---

![[Pasted image 20260712201848.png]]

**Two-Phase Commit**, или **2PC**, — это протокол распределённой транзакции, который позволяет нескольким участникам либо **всем вместе зафиксировать изменения**, либо **всем вместе откатиться**.

Главная цель:

```text
Все участники сделали COMMIT
или
все участники сделали ROLLBACK
```

2PC пытается обеспечить атомарность в распределённой системе.

Пример:

```text
Нужно списать деньги в одной базе
и зачислить деньги в другой базе.

Если списание прошло, а зачисление нет — плохо.
Нужно, чтобы обе операции либо завершились успешно, либо обе отменились.
```

---

# 1. Участники 2PC

В 2PC есть две основные роли.

### Coordinator

**Coordinator** — координатор транзакции.

Он управляет процессом:

- спрашивает участников, готовы ли они зафиксировать изменения;
- принимает финальное решение;
- рассылает команду `COMMIT` или `ROLLBACK`.

### Participants

**Participants** — участники транзакции.

Это могут быть:

- базы данных;
- очереди сообщений;
- сервисы;
- transaction managers;
- любые ресурсы, участвующие в распределённой транзакции.

Пример:

```text
Coordinator
 ├── Orders DB
 ├── Payments DB
 └── Inventory DB
```

---

# 2. Зачем нужен 2PC

Обычная транзакция в одной базе:

```sql
BEGIN;

UPDATE accounts SET balance = balance - 100 WHERE id = 1;
UPDATE accounts SET balance = balance + 100 WHERE id = 2;

COMMIT;
```

Всё происходит внутри одной БД.

Но если данные лежат в разных системах:

```text
Bank A DB
Bank B DB
```

одна обычная транзакция уже не поможет.

2PC решает это через две фазы:

```text
Phase 1: Prepare / Voting
Phase 2: Commit / Abort
```

---

# 3. Фаза 1 — Prepare / Voting

На первой фазе координатор спрашивает всех участников:

```text
Вы готовы зафиксировать транзакцию?
```

Каждый участник выполняет локальную подготовку:

- проверяет, может ли выполнить изменения;
- делает нужные блокировки;
- записывает состояние в журнал;
- готовит транзакцию к коммиту;
- отвечает `YES` или `NO`.

```mermaid
sequenceDiagram
    participant C as Coordinator
    participant A as Participant A
    participant B as Participant B
    participant D as Participant C

    C->>A: PREPARE
    C->>B: PREPARE
    C->>D: PREPARE

    A-->>C: YES
    B-->>C: YES
    D-->>C: YES
```

Если все ответили `YES`, координатор может переходить к коммиту.

Если хотя бы один ответил `NO`, вся транзакция должна быть отменена.

---

# 4. Фаза 2 — Commit / Abort

На второй фазе координатор принимает финальное решение.

## Если все ответили YES

Координатор отправляет всем:

```text
COMMIT
```

```mermaid
sequenceDiagram
    participant C as Coordinator
    participant A as Participant A
    participant B as Participant B

    C->>A: COMMIT
    C->>B: COMMIT

    A-->>C: ACK
    B-->>C: ACK
```

## Если хотя бы один ответил NO

Координатор отправляет всем:

```text
ROLLBACK
```

```mermaid
sequenceDiagram
    participant C as Coordinator
    participant A as Participant A
    participant B as Participant B

    C->>A: ROLLBACK
    C->>B: ROLLBACK

    A-->>C: ACK
    B-->>C: ACK
```

---

# 5. Полная схема 2PC

```mermaid
flowchart TD
    A["Start distributed transaction"] --> B["Coordinator sends PREPARE"]
    B --> C{"All participants voted YES?"}
    C -->|Yes| D["Coordinator writes COMMIT decision"]
    D --> E["Coordinator sends COMMIT"]
    E --> F["Participants commit"]
    F --> G["Transaction completed"]

    C -->|No| H["Coordinator writes ABORT decision"]
    H --> I["Coordinator sends ROLLBACK"]
    I --> J["Participants rollback"]
    J --> K["Transaction aborted"]
```

---

# 6. Пример из жизни

Допустим, интернет-магазин должен:

1. Создать заказ в `orders_db`.
2. Списать деньги в `payments_db`.
3. Уменьшить остаток товара в `inventory_db`.

2PC работает так:

```text
Coordinator:
  "Orders DB, ты готов?"
  "Payments DB, ты готов?"
  "Inventory DB, ты готов?"

Orders DB: YES
Payments DB: YES
Inventory DB: YES

Coordinator:
  "Все коммитим"
```

Если `Payments DB` отвечает `NO`:

```text
Coordinator:
  "Все откатываемся"
```

---

# 9. Псевдокод координатора

```python
class Coordinator:
    def __init__(self, participants: list) -> None:
        self.participants = participants

    def run_transaction(self) -> None:
        prepared_participants = []

        try:
            for participant in self.participants:
                vote = participant.prepare()

                if vote != "YES":
                    raise RuntimeError("Participant voted NO")

                prepared_participants.append(participant)

            self.write_decision_to_log("COMMIT")

            for participant in prepared_participants:
                participant.commit()

        except Exception:
            self.write_decision_to_log("ROLLBACK")

            for participant in prepared_participants:
                participant.rollback()

            raise

    def write_decision_to_log(self, decision: str) -> None:
        print(f"Decision saved: {decision}")
```

---

# 10. Псевдокод участника

```python
class Participant:
    def __init__(self, name: str) -> None:
        self.name = name
        self.prepared = False

    def prepare(self) -> str:
        print(f"{self.name}: prepare")

        try:
            self.lock_resources()
            self.write_prepare_log()
            self.prepared = True
            return "YES"
        except Exception:
            return "NO"

    def commit(self) -> None:
        print(f"{self.name}: commit")
        self.apply_changes()
        self.release_locks()
        self.prepared = False

    def rollback(self) -> None:
        print(f"{self.name}: rollback")
        self.undo_changes()
        self.release_locks()
        self.prepared = False

    def lock_resources(self) -> None:
        pass

    def write_prepare_log(self) -> None:
        pass

    def apply_changes(self) -> None:
        pass

    def undo_changes(self) -> None:
        pass

    def release_locks(self) -> None:
        pass
```

---

# 11. Главная проблема 2PC — блокировки

2PC — блокирующий протокол.

Если участник ответил `YES` на prepare, он обычно должен держать ресурсы до финального решения.

Проблема:

```text
Participant ответил YES
Coordinator упал
Participant не знает, делать COMMIT или ROLLBACK
Participant ждёт
Ресурсы заблокированы
```

Это может приводить к:

- долгим блокировкам;
- задержкам;
- снижению пропускной способности;
- зависшим транзакциям;
- ручному вмешательству администратора.

---

# 15. Failure scenarios

## Сценарий 1. Участник упал до prepare

```text
Coordinator отправил PREPARE
Participant не ответил
```

Координатор по timeout принимает решение:

```text
ROLLBACK
```

## Сценарий 2. Участник ответил NO

```text
Participant B: NO
```

Координатор отправляет всем:

```text
ROLLBACK
```

## Сценарий 3. Координатор упал до решения

Если участники ещё не голосовали `YES`, обычно можно откатиться.

Но если участник уже в состоянии `PREPARED`, он не может безопасно решить сам.

## Сценарий 4. Координатор упал после решения COMMIT

Если координатор успел записать `COMMIT` в durable log, после восстановления он продолжит рассылать `COMMIT`.

## Сценарий 5. Участник упал после prepare

После рестарта он видит в своём логе:

```text
PREPARED
```

Он должен спросить координатора:

```text
Что было решено: COMMIT или ROLLBACK?
```

## Сценарий 6. ACK потерялся

Координатор может повторно отправить `COMMIT` или `ROLLBACK`.

Поэтому эти операции должны быть идемпотентными.

---

# 16. Idempotency в 2PC

Даже в 2PC операции должны выдерживать повторы сообщений.

```text
Coordinator отправил COMMIT
Participant сделал COMMIT
ACK потерялся
Coordinator снова отправил COMMIT
```

Участник не должен ломаться от повторного `COMMIT`.

Пример:

```python
def commit(transaction_id: str) -> None:
    state = get_transaction_state(transaction_id)

    if state == "COMMITTED":
        return

    if state != "PREPARED":
        raise RuntimeError("Cannot commit non-prepared transaction")

    apply_commit(transaction_id)
    mark_committed(transaction_id)
```

---

# 17. Timeout в 2PC

Timeout помогает не ждать бесконечно.

Например:

```text
Coordinator отправил PREPARE
Participant не отвечает 30 секунд
Coordinator решает ROLLBACK
```

Но timeout не решает главную проблему, когда участник уже в состоянии `PREPARED` и ждёт финального решения.

В состоянии `PREPARED` участник не всегда может сам решить, что делать.

---

