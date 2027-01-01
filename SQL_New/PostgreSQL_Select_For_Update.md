---
title: "SELECT FOR UPDATE in PostgreSQL"
aliases:
  - "PostgreSQL Row Locking"
  - "Row Lock Modes and Wait Policies"
tags:
  - postgresql
  - sql
  - блокировки
  - конкурентность
  - locking
  - concurrency
---

# SELECT FOR UPDATE in PostgreSQL

**SELECT ... FOR UPDATE** locks the rows it returns so another transaction cannot change or delete them while you decide what to write. Keep the read and the write in one transaction. Ordinary readers can still read a visible version of the row.

## Prevent a lost update

Consider two withdrawals of 10 from an account with a balance of 100. The same read-modify-write pattern occurs with counters and rating calculations.

```sql
CREATE TABLE accounts (
    id      int PRIMARY KEY,
    balance int NOT NULL
);
INSERT INTO accounts VALUES (1, 100);
```

At PostgreSQL's default `READ COMMITTED` isolation level, a plain `SELECT` allows another transaction to change the balance before your `UPDATE`. Both clients can calculate the same new balance.

| Step | Session A | Session B |
| --- | --- | --- |
| 1 | `BEGIN;` | `BEGIN;` |
| 2 | `SELECT balance FROM accounts WHERE id = 1;` returns 100 | The same query returns 100 |
| 3 | `UPDATE accounts SET balance = 90 WHERE id = 1;` | The same update waits for A |
| 4 | `COMMIT;` | The update sets the balance to 90 again |
| 5 | | `COMMIT;` |

The final balance is **90**. One withdrawal disappeared because B wrote a value computed from an earlier read.

Start again at 100. Have both clients lock the account before calculating the new balance. Here is session A's transaction.

```sql
BEGIN;
SELECT balance FROM accounts WHERE id = 1 FOR UPDATE;  -- Exclusive row lock
-- Calculate the new balance
UPDATE accounts SET balance = 90 WHERE id = 1;
COMMIT;  -- Release the lock
```

B's locking read waits until A commits. B then reads 90, calculates 80 and writes 80. The second client must recalculate from the value it receives.

### Prefer one atomic statement when possible

```sql
UPDATE accounts
SET balance = balance - 10
WHERE id = 1 AND balance >= 10;   -- Check the balance in the same statement
```

The `UPDATE` acquires a row lock implicitly. If a competing update commits while this statement waits, PostgreSQL checks the condition again against the updated row at `READ COMMITTED`. A balance below 10 means zero rows updated.

Use an explicit locking read when the decision spans multiple rows or tables, or when the calculation depends on data that cannot be handled in one statement. Lock all relevant existing rows in a consistent order.

## Choose a row lock mode

| Lock on a parent row | Blocks competing updates and deletes | Blocks a child insert that checks the foreign key |
| --- | --- | --- |
| `FOR UPDATE` | Yes | Yes |
| `FOR NO KEY UPDATE` | Yes | No |

`FOR UPDATE` conflicts with every other row lock mode, including the `FOR KEY SHARE` lock that a foreign key check takes on the parent. Use it when planning to delete the row or change a referenced key. For ordinary changes such as updating a balance, `FOR NO KEY UPDATE` usually suffices.

PostgreSQL takes the stronger lock automatically for a `DELETE` or an `UPDATE` targeting a column covered by a unique index eligible as a foreign key target. Partial indexes and expression indexes do not qualify. Other updates take `FOR NO KEY UPDATE`.

Run the setup once, then execute the labeled sections in separate sessions.

```sql
CREATE TABLE users  (id int PRIMARY KEY);
CREATE TABLE orders (
    id      serial PRIMARY KEY,
    user_id int NOT NULL REFERENCES users(id)
);
INSERT INTO users VALUES (1);

-- Session A
BEGIN;
SELECT id FROM users WHERE id = 1 FOR UPDATE;          -- Keep the lock

-- Session B, in parallel
INSERT INTO orders (user_id) VALUES (1);               -- Waits until A ends

-- Repeat with FOR NO KEY UPDATE in A to let B proceed immediately.
```

Commit or roll back A to release B. Repeat with the weaker mode to see the child insert proceed while A's transaction remains open. See [Tantor's article on when FOR UPDATE is stronger than necessary](https://habr.com/ru/companies/tantor/articles/940066/).

## Choose how to handle contention

### Claim available tasks with SKIP LOCKED

When several workers request the first pending task, they can all wait for the same row. `SKIP LOCKED` lets each worker move on to a row it can lock immediately. This suits a PostgreSQL queue or an outbox shared by several application instances, including Kubernetes replicas.

```sql
CREATE TABLE tasks (
    id      serial PRIMARY KEY,
    payload text NOT NULL,
    status  text NOT NULL DEFAULT 'pending'
);
INSERT INTO tasks (payload) VALUES ('a'),('b'),('c'),('d'),('e'),('f');

-- Claim the next available task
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

Commit the claim promptly. Each worker receives the ID it claimed. A skipped row may still be pending, so an empty result only tells you that no matching row was available to this worker.

> [!warning] Recover abandoned tasks
> If a worker crashes after the claim commits, the task remains in `processing`. Record a claim time or lease and return expired claims to `pending`.

### Fail immediately or limit the wait

By default a lock wait can last indefinitely, tying up a transaction and its pooled connection.

| Policy | Behavior | SQLSTATE |
| --- | --- | --- |
| `FOR UPDATE NOWAIT` | Fails immediately if the row lock is unavailable | `55P03` |
| `SET LOCAL lock_timeout = '300ms'` | Allows up to 300 ms per lock acquisition attempt | `55P03` |

Create the invoice and commit the setup. In another session run `BEGIN;` and `SELECT * FROM invoices WHERE id = 1 FOR UPDATE;`. Leave that transaction open while testing both alternatives in the original session.

```sql
CREATE TABLE invoices (id int PRIMARY KEY, status text NOT NULL);
INSERT INTO invoices VALUES (1, 'open');

-- NOWAIT
BEGIN;
SELECT status FROM invoices WHERE id = 1 FOR UPDATE NOWAIT;
-- ERROR: could not obtain lock on row in relation "invoices" (SQLSTATE 55P03)
ROLLBACK;

-- lock_timeout applies only to this transaction
BEGIN;
SET LOCAL lock_timeout = '300ms';
SELECT status FROM invoices WHERE id = 1 FOR UPDATE;
-- After 300 ms: ERROR ... (SQLSTATE 55P03)
ROLLBACK;
```

Release the holding transaction with `ROLLBACK;`. The local setting expires at the end of the transaction that set it.

> [!important] Limit the wait on the server
> A client timeout such as Go's `context.WithTimeout` may fail to cancel a query if the client loses power or the network fails. Detecting a dead connection through TCP keepalive can take hours. A server-side `lock_timeout` limits the waiting statement independently. To limit the lifetime of the holder, consider `idle_in_transaction_session_timeout` for idle transactions or `transaction_timeout` where supported.

## Prevent and retry deadlocks

A **deadlock** occurs when transactions form a cycle of waits. PostgreSQL breaks the cycle by aborting one transaction with `40P01`.

Use a fresh schema for this example because it creates its own `accounts` table.

```sql
CREATE TABLE accounts (id int PRIMARY KEY, balance int NOT NULL);
INSERT INTO accounts VALUES (1, 100), (2, 100);
```

| Step | Session A transfers from 1 to 2 | Session B transfers from 2 to 1 |
| --- | --- | --- |
| 1 | `BEGIN;` | `BEGIN;` |
| 2 | `SELECT id FROM accounts WHERE id = 1 FOR UPDATE;` | `SELECT id FROM accounts WHERE id = 2 FOR UPDATE;` |
| 3 | `SELECT id FROM accounts WHERE id = 2 FOR UPDATE;` waits for B | |
| 4 | | `SELECT id FROM accounts WHERE id = 1 FOR UPDATE;` waits for A |

```text
ERROR: deadlock detected (SQLSTATE 40P01)
```

Acquire locks in ascending account ID order in every transfer. If a deadlock still occurs, retry the whole transaction with a bounded number of attempts.

> [!warning] Sort only the lock requests
> Preserve `from_id` and `to_id` for the debit and credit. Sorting those variables would send both transfers in the same direction.

The Python examples use Psycopg 3. Set `DSN` to the connection string for a scratch database. This helper starts two concurrent calls and passes exceptions back to the caller.

```python
import time
from concurrent.futures import ThreadPoolExecutor

import psycopg
from psycopg import errors


def run_parallel(left, right):
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(left), pool.submit(right)]
        return [job.result() for job in jobs]
```

```python
def transfer(from_id: int, to_id: int, amount: int = 10, ordered: bool = True):
    with psycopg.connect(DSN) as conn:
        first, second = from_id, to_id
        if ordered and first > second:
            first, second = second, first          # Order only the locks

        conn.execute("SELECT id FROM accounts WHERE id = %s FOR UPDATE", (first,))
        time.sleep(0.08)                           # Pause between locks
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


# 1) Unordered requests can trigger DeadlockDetected
# run_parallel(lambda: transfer(1, 2, ordered=False), lambda: transfer(2, 1, ordered=False))

# 2) Retry unordered transfers after a deadlock
run_parallel(
    lambda: with_retry(lambda: transfer(1, 2, ordered=False)),
    lambda: with_retry(lambda: transfer(2, 1, ordered=False)),
)

# 3) Locking by ID prevents this cycle
run_parallel(lambda: transfer(1, 2), lambda: transfer(2, 1))
```

The pauses make an overlap easier to observe. In the ordered example both transfers first request account 1, so one waits before it can hold account 2. With both transfers committed, each account returns to 100.

## Protect a check followed by an insert

Suppose a fraud prevention rule allows one payment per user in any 60-second window. Two transactions can each count zero recent payments and both insert one. A locking read of matching payment rows cannot help when **no matching row exists**.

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
        time.sleep(0.1)  # Let both transactions finish the check
        conn.execute("INSERT INTO payments (user_id) VALUES (%s)", (user_id,))
# Two concurrent calls can create two payments within 60 seconds.
```

### Enforce a fixed calendar minute with a unique index

If the rule allows one payment per calendar minute, index the user and the truncated timestamp. Start with an empty table or remove conflicting test data before building the index.

```sql
CREATE UNIQUE INDEX payments_one_per_minute
ON payments (user_id, date_trunc('minute', created_at));

INSERT INTO payments (user_id) VALUES (1)
ON CONFLICT DO NOTHING;
```

```python
def pay_unique_index(user_id: int):
    with psycopg.connect(DSN) as conn:
        conn.execute(
            "INSERT INTO payments (user_id) VALUES (%s) ON CONFLICT DO NOTHING",
            (user_id,),
        )
```

A payment at 12:00:59 and another at 12:01:00 fall into different buckets. A unique index on these buckets therefore allows both. A partial index predicate using `now()` also fails because index predicates require immutable functions (`42P17`).

### Serialize a rolling-window check by user

For the original rule, test this alternative on a fresh copy of the payments table without the fixed-minute index. A transaction-level [[PostgreSQL_Advisory_Locks|advisory lock]] can protect a user ID even before a payment exists. PostgreSQL releases it at commit or rollback.

```sql
BEGIN;
SELECT pg_advisory_xact_lock(42);   -- 42 = user_id
-- Check count(*) and insert if eligible
COMMIT;                              -- Release the lock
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

At `READ COMMITTED`, the second transaction waits on the key and then runs the count with a fresh statement snapshot that sees the first transaction's commit. Every payment writer must follow the same locking protocol. The example uses `now()`, which reflects transaction start time. Account for that distinction if a long wait could affect the window.

## Keep slow operations outside the lock

Calling an HTTP service, sending email or waiting for user input while holding a row lock delays every conflicting writer. A growing queue can exhaust the connection pool, trigger timeouts and HTTP 500 responses, and increase deadlock risk.

```python
import requests

GATEWAY = "https://antifraud.example/check"


# The row stays locked throughout the HTTP request.
def charge_bad():
    with psycopg.connect(DSN) as conn:
        conn.execute("SELECT id FROM accounts WHERE id = 1 FOR UPDATE")
        requests.get(GATEWAY, timeout=5)        # Network call inside the transaction
        conn.execute("UPDATE accounts SET balance = balance - 1 WHERE id = 1")


# Call the service first, then start a short transaction.
def charge_good():
    requests.get(GATEWAY, timeout=5)
    with psycopg.connect(DSN) as conn:
        conn.execute("SELECT id FROM accounts WHERE id = 1 FOR UPDATE")
        conn.execute("UPDATE accounts SET balance = balance - 1 WHERE id = 1")
```

Keep only quick database operations and short calculations between the locking read and commit. Move slow work before `BEGIN` or after `COMMIT` when the business rules allow it. These examples illustrate lock duration only. A real application must also validate the fraud check response.

## Understand ordering after a lock wait

At `READ COMMITTED`, PostgreSQL can order candidate rows before locking them. If another transaction changes a sort key while the query waits, PostgreSQL can return the updated row in its original position without sorting the result again.

```sql
CREATE TABLE jobs (name text PRIMARY KEY, priority int NOT NULL);
INSERT INTO jobs VALUES ('A', 1), ('B', 2), ('C', 3);
CREATE INDEX jobs_priority_idx ON jobs (priority DESC);
```

Begin a transaction in each session.

| Step | Session A | Session B |
| --- | --- | --- |
| 1 | `SELECT * FROM jobs WHERE name = 'C' FOR UPDATE;` | |
| 2 | | `SELECT name, priority FROM jobs ORDER BY priority DESC LIMIT 2 FOR UPDATE;` waits on C |
| 3 | `UPDATE jobs SET priority = 0 WHERE name = 'C'; COMMIT;` | |
| 4 | | Receives `[(C,0), (B,2)]` |

The current top two are `[(B,2), (A,1)]`. To sort the locked versions, move the locking clause into a subquery and apply the order and limit outside.

```sql
SELECT * FROM (
    SELECT name, priority FROM jobs FOR UPDATE
) ss
ORDER BY priority DESC
LIMIT 2;
```

> [!warning] The inner query locks all rows
> Without an inner filter or limit, this workaround locks every job even though the outer query returns only two. Consider the cost on a large table.

At `REPEATABLE READ` or `SERIALIZABLE`, the concurrent change in this example causes a serialization failure (`40001`). Retry the transaction.

## Diagnose blocked sessions

```sql
-- Identify blockers
SELECT
    a.pid,
    a.state,
    a.wait_event_type,
    a.wait_event,
    pg_blocking_pids(a.pid) AS blocked_by,
    left(a.query, 80)       AS query
FROM pg_stat_activity a
WHERE cardinality(pg_blocking_pids(a.pid)) > 0;

-- Show waiting requests and advisory locks
SELECT locktype, relation::regclass, mode, granted, pid
FROM pg_locks
WHERE NOT granted OR locktype = 'advisory';
```

The first query lists waiting processes and the process IDs blocking them. The second shows ungranted lock requests and advisory locks. Match the process IDs to investigate a wait.

## Error reference

| SQLSTATE | Psycopg 3 exception | Cause |
| --- | --- | --- |
| `55P03` | `errors.LockNotAvailable` | `NOWAIT` or an expired `lock_timeout` |
| `40P01` | `errors.DeadlockDetected` | Deadlock |
| `40001` | `errors.SerializationFailure` | Serialization conflict at `REPEATABLE READ` or `SERIALIZABLE` |
| `42P17` | `errors.InvalidObjectDefinition` | An index predicate uses a non-immutable function |
