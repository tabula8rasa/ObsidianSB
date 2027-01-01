---
title: "PostgreSQL Advisory Locks"
aliases:
  - "Advisory Locks in PostgreSQL"
  - "Advisory locks в PostgreSQL"
tags:
  - postgresql
  - sql
  - блокировки
  - advisory-lock
  - pgbouncer
  - python
  - habr
---

# PostgreSQL Advisory Locks

An **advisory lock** lets cooperating applications reserve a numeric key in PostgreSQL. For example, two requests can use the same user ID to take turns checking and inserting a payment even when no payment row exists yet.

## Why a 60-second payment limit needs only a brief lock

Suppose an anti-fraud rule allows at most one payment per user every 60 seconds. The database has two separate jobs.

| Mechanism | Question it answers | Lifetime |
| --- | --- | --- |
| Payment row with `created_at` | Has a minute passed since the previous payment? | As long as the row exists |
| Exclusive transaction-level advisory lock | Which request may check and insert right now? | From acquisition to the end of the transaction, often milliseconds |

The predicate `WHERE created_at > now() - interval '60 seconds'` defines the time window. The lock keeps one request's check and insert together. Suppose user `42` clicks the payment button twice under `READ COMMITTED` isolation.

| Time | Request A | Request B |
| --- | --- | --- |
| 0 ms | Begins and locks key `42` | Begins, requests key `42`, and waits |
| 5 ms | Counts zero payments in the previous minute | Waits |
| 10 ms | Inserts the payment and commits, releasing the lock | Acquires the lock |
| 11 ms | Finished | Counts **one** payment and exits |

A held the lock for about **10 milliseconds**. The payment timestamp continues to enforce the limit after both requests finish. A new request 61 seconds later can proceed if no intervening payment exists.

Think of two cashiers sharing a ledger in a private office. The occupied sign keeps the second cashier outside while the first checks the ledger and writes an entry. The next cashier looks at the recorded time, `10:15:03`, to decide whether another payment is allowed.

## What the key protects

PostgreSQL acquires ordinary [[Database_Lock_Types|database locks]] automatically when a statement such as `UPDATE` changes a row. An application may also need to coordinate work that has no corresponding row.

- Only one application instance should build a particular report at a time.
- Two workers should never process `/path/file.txt` simultaneously.
- A payment check must finish before another request checks the same account.

The application assigns a meaning to a `bigint` key. PostgreSQL ensures that two sessions in the same database cannot hold exclusive advisory locks on the same key simultaneously. Every participant must request the agreed key. A direct insert can bypass the entire protocol.

PostgreSQL keeps advisory locks in memory. A server restart clears them.

> [!note] Additional detail about lock scope
> Advisory locks are independent of `FOR UPDATE` and table locks. Key `123` in database `app1` and key `123` in database `app2` can be held independently.

## Session-level locks

A session here means the connection to the PostgreSQL backend. A client connection to PgBouncer may use several different backends over its lifetime.

### Acquire and release a lock

Run the statements in the indicated sessions. B waits at its first statement until A unlocks.

```sql
-- Session A
SELECT pg_advisory_lock(123);     -- A can start work.

-- Session B, while A is working
SELECT pg_advisory_lock(123);     -- Waits for A.

-- Session A
SELECT pg_advisory_unlock(123);   -- B wakes up and acquires the lock.
```

B now owns the lock. Release it in B when finished or close that session.

> [!warning] A session lock survives both `COMMIT` and `ROLLBACK`
> Release it explicitly with `pg_advisory_unlock` or end the backend session. Returning a connection to a pool can leave the lock held long after the application has finished its work.

### Observe the wait in Python

The examples use Psycopg 3. Set the connection string (`DSN`) to a test database. Later examples reuse `psycopg` and `DSN`. The printed messages remain in their original language to match the sample output.

```python
# pip install "psycopg[binary]"
import threading
import time

import psycopg

DSN = "postgresql://user:password@localhost:5432/testdb"
KEY = 123


def worker(name: str, work_seconds: float):
    # A session lock works across statements in autocommit mode.
    with psycopg.connect(DSN, autocommit=True) as conn:
        t0 = time.perf_counter()
        print(f"[{name}] пытаюсь взять лок")
        conn.execute("SELECT pg_advisory_lock(%s)", (KEY,))
        print(f"[{name}] лок взят через {time.perf_counter() - t0:.1f}с")

        time.sleep(work_seconds)          # Simulate expensive work.

        conn.execute("SELECT pg_advisory_unlock(%s)", (KEY,))
        print(f"[{name}] лок отпущен")


a = threading.Thread(target=worker, args=("A", 2))
b = threading.Thread(target=worker, args=("B", 0))
a.start(); time.sleep(0.2); b.start()
a.join(); b.join()
```

One possible output excerpt follows. The last two messages may appear in either order.

```text
[A] пытаюсь взять лок
[A] лок взят через 0.0с
[B] пытаюсь взять лок
[B] лок взят через 1.8с
[A] лок отпущен
```

A acquired the lock immediately and worked for two seconds. B started about 0.2 seconds later and waited for the remaining 1.8 seconds.

### Derive a numeric key from a file path

The Habr example takes the first 64 bits of an MD5 digest to generate the same numeric key for the same path.

```sql
SELECT pg_advisory_lock(
    ('x' || md5('/path/to/my/file.txt'))::bit(64)::bigint
);
```

1. `md5(...)` returns 32 hexadecimal characters.
2. The prefix `'x' || ...` marks the string as hexadecimal for conversion to bits.
3. `::bit(64)` keeps the first 64 bits, equivalent to 16 hexadecimal characters.
4. `::bigint` interprets them as a signed 64-bit integer.

Python produces the same key when the text encoding matches.

```python
import hashlib


def key_from_str(s: str) -> int:
    """Interpret the first eight digest bytes as a signed 64-bit integer."""
    return int.from_bytes(hashlib.md5(s.encode()).digest()[:8], "big", signed=True)


with psycopg.connect(DSN, autocommit=True) as conn:
    key = key_from_str("/path/to/my/file.txt")
    conn.execute("SELECT pg_advisory_lock(%s)", (key,))
    ...
    conn.execute("SELECT pg_advisory_unlock(%s)", (key,))
```

> [!note] Additional detail about collisions
> Different paths can occasionally map to one key. If both workers wait for their turn, two unrelated files will be processed sequentially. A worker that skips busy keys could instead skip a file.

### Skip a busy report with `pg_try_advisory_lock`

Suppose every application instance starts the daily report at midnight. The first instance to acquire the key should build the report. Other instances should exit immediately if the key is busy.

```sql
SELECT pg_try_advisory_lock(
    ('x' || md5('create complicated report'))::bit(64)::bigint
);
-- true  → acquired, start work
-- false → another session holds the lock, exit
```

Here `build_report` stands for the application's reporting function.

```python
def run_daily_report():
    key = key_from_str("create complicated report")
    with psycopg.connect(DSN, autocommit=True) as conn:
        got = conn.execute("SELECT pg_try_advisory_lock(%s)", (key,)).fetchone()[0]
        if not got:
            print("отчёт уже считает другой экземпляр, выхожу")
            return
        try:
            build_report()                     # Expensive operation
        finally:
            conn.execute("SELECT pg_advisory_unlock(%s)", (key,))
```

Use `pg_advisory_lock` when every caller must eventually do its own work. Use `pg_try_advisory_lock` when an overlapping caller can skip the job. A late instance can still acquire the key after the first finishes. If the report must run only once per day, also record the run date durably.

## Why PgBouncer changes the choice

PostgreSQL uses a separate operating system process for each client connection. PgBouncer lets many clients reuse a smaller pool of persistent server connections.

| Pooling mode | Backend assignment | Session-level locks |
| --- | --- | --- |
| Session | One backend for the entire client session | Behave much like a direct connection |
| Transaction | A backend for each transaction, possibly a different one each time | Ownership can outlive the client's use of the backend |

In transaction pooling, three transactions might use three different connections.

```text
SELECT ...;                  → connection 1
BEGIN; ...; COMMIT;          → connection 15
SELECT ...;                  → connection 12 (possibly 1 again)
```

If connection 1 runs `pg_advisory_lock(123)` and connection 12 runs `pg_advisory_unlock(123)`, the latter cannot release connection 1's lock. A different client that inherits connection 1 may even acquire the same lock again because PostgreSQL sees the same owner.

> [!warning] A quiet development pool can hide this problem
> Reusing one backend by chance can make tests pass. Production traffic changes the assignment pattern, causing intermittent waits and unexpected overlap.

## Transaction-level locks

Use `pg_advisory_xact_lock` to wait or `pg_try_advisory_xact_lock` to return immediately. Acquire the lock and perform the work in one transaction. PostgreSQL releases the lock at `COMMIT` or `ROLLBACK`. This works with both session and transaction pooling because one backend handles the transaction.

The application must check the result of the first query before running the report. The following SQL sketches that control flow.

```sql
BEGIN;

SELECT pg_try_advisory_xact_lock(
    ('x' || md5('create daily 00:00 report'))::bit(64)::bigint
);
-- false → ROLLBACK or COMMIT and stop here
-- true  → run the report

SELECT ... JOIN ... JOIN ... WHERE ...;   -- Expensive report

COMMIT;   -- PostgreSQL releases the lock automatically.
```

The Python version makes the branch explicit.

```python
def run_daily_report_xact():
    key = key_from_str("create daily 00:00 report")
    with psycopg.connect(DSN) as conn:        # Commit or roll back on exit.
        got = conn.execute(
            "SELECT pg_try_advisory_xact_lock(%s)", (key,)
        ).fetchone()[0]
        if not got:
            return                            # Leaving the block ends the transaction.
        build_report(conn)
    # The lock has been released.
```

> [!note] Additional detail about automatic release
> There is no `pg_advisory_xact_unlock`. A transaction-level lock has no explicit unlock operation.

> [!warning] Long transactions occupy pool connections
> Several hour-long video jobs can exhaust the backend pool and leave unrelated requests waiting. Use a short transaction to claim a job with a `status` column and `FOR UPDATE SKIP LOCKED`, then process it outside the transaction. See [[PostgreSQL_Select_For_Update|SELECT FOR UPDATE in PostgreSQL]].

## Enforce the payment limit

A query using `FOR UPDATE` cannot lock a payment row that does not exist yet. Use the user's ID as the advisory key. Assume the `payments` table supplies a creation timestamp by default.

```python
COUNT_SQL = (
    "SELECT count(*) FROM payments "
    "WHERE user_id = %s AND created_at > now()::timestamp - interval '60 seconds'"
)


def pay_with_advisory_lock(user_id: int):
    with psycopg.connect(DSN) as conn:                          # BEGIN
        conn.execute("SELECT pg_advisory_xact_lock(%s)", (user_id,))   # Wait for this user.
        (n,) = conn.execute(COUNT_SQL, (user_id,)).fetchone()
        if n > 0:
            return                                              # A recent payment exists.
        conn.execute("INSERT INTO payments (user_id) VALUES (%s)", (user_id,))
    # Commit on exit. The next waiter can acquire the lock.
```

1. Every writer requests the same key for user `42`. Only one can enter the check-and-insert sequence at a time.
2. The second request waits for the first to commit.
3. The second request issues a **separate** count query, sees the committed payment, and exits.
4. Requests for other users have different keys and can proceed independently.

> [!warning] Additional requirement for isolation
> This pattern relies on PostgreSQL's default `READ COMMITTED` isolation. Each statement gets a fresh snapshot. Under `REPEATABLE READ`, the lock query establishes the transaction snapshot before the wait. The count can then miss the payment committed during the wait, allowing a duplicate.

> [!warning] Additional requirement for writers
> Every payment insertion path must take the same lock. Even a single writer that bypasses the protocol can break the rule.

PostgreSQL's `now()` refers to the transaction start. For a long wait, the example measures the window from that earlier instant. Keep this transaction short.

## Lock modes, ownership, and inspection

### Shared and exclusive access

| Mode | Functions | Compatibility across sessions on the same key |
| --- | --- | --- |
| Exclusive | `pg_advisory_lock`, `pg_advisory_xact_lock` and their try variants | One writer, no other readers or writers |
| Shared | `pg_advisory_lock_shared`, `pg_advisory_xact_lock_shared` and their try variants | Many readers together, no writer |

### Repeated acquisition in one session

A session never waits for itself. Each successful session-level acquisition needs a matching release, even if the same backend acquires the same key twice.

```sql
SELECT pg_advisory_lock(1);
SELECT pg_advisory_lock(1);     -- Same session, no wait. Count = 2.
SELECT pg_advisory_unlock(1);   -- Count = 1. Still held.
SELECT pg_advisory_unlock(1);   -- Count = 0. Released.
```

### Find holders and waiters

```sql
SELECT objid, "mode"
FROM pg_locks
WHERE locktype = 'advisory';
```

The mode is `ExclusiveLock` or `ShareLock`. For a nonnegative `bigint` key below $2^{32}$, `objid` equals the original key.

> [!note] Additional detail for large keys
> PostgreSQL stores the high 32 bits of a `bigint` key in `classid` and the low 32 bits in `objid`, with `objsubid = 1`. Small nonnegative keys have `classid = 0`. For a key derived from a file path, inspect both halves.

```sql
SELECT pid, classid, objid, objsubid, mode, granted
FROM pg_locks
WHERE locktype = 'advisory';
-- granted = false means the process identified by pid is waiting.
```

## Supplementary function reference

| Function | Waits for the key? | Scope | Result |
| --- | --- | --- | --- |
| `pg_advisory_lock(key)` | Yes | Session | `void` |
| `pg_try_advisory_lock(key)` | No | Session | Boolean indicating success |
| `pg_advisory_unlock(key)` | — | Session | Boolean indicating whether a lock was released |
| `pg_advisory_unlock_all()` | — | Session | `void`, releases all session-level advisory locks |
| `pg_advisory_xact_lock(key)` | Yes | Transaction | `void` |
| `pg_try_advisory_xact_lock(key)` | No | Transaction | Boolean indicating success |

The keyed functions have `_shared` variants and accept either one `bigint` or two `int` arguments. A pair such as `pg_advisory_lock(key1 int, key2 int)` can encode the entity type in the first integer and the entity ID in the second.

```sql
SELECT pg_advisory_xact_lock(1, 42);   -- 1 = payments, 42 = user_id
```

> [!warning] Key formats use separate namespaces
> `pg_advisory_lock(123)` and `pg_advisory_lock(0, 123)` do not conflict. Choose one format consistently across all writers.

> [!warning] Additional detail about deadlocks
> If A holds key 1 and requests key 2 while B holds key 2 and requests key 1, PostgreSQL can report a deadlock (`40P01`). Always acquire multiple keys in a consistent order.

## Choosing a lock

| Workload | Recommended approach |
| --- | --- |
| Short transaction lasting milliseconds to seconds | Default to `pg_advisory_xact_lock` for automatic release and compatibility with transaction pooling. |
| Minutes or hours of work on a direct or session-pooled connection | Use `pg_advisory_lock` if you can dedicate a backend. Release it in `finally`. |
| Long job with transaction pooling | Claim the job with a status field and `SKIP LOCKED`, then release the connection. |
| Only one overlapping caller needs to work | Use the matching `pg_try_advisory_lock` or `pg_try_advisory_xact_lock` and handle `false` immediately. |
