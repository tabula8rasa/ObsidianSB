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
  - habr
---

# PostgreSQL Advisory Locks

An **advisory lock** is a PostgreSQL lock on a numeric key whose meaning the application defines. Within one database, only one session at a time can hold an exclusive advisory lock on a given key.

## Why use two numbers instead of one?

PostgreSQL accepts either one `bigint` or two `integer` values as a single lock key. Use `pg_advisory_xact_lock(42)` when the ID alone uniquely identifies the resource.

If user IDs and report IDs can overlap, the application can use the first number as a namespace and the second as the resource ID. For example, `(1, 42)` reserves payment checks for user 42, while `(2, 42)` reserves report 42. These operations can run concurrently. If both used `42` alone, one would have to wait.

The two key formats occupy separate key spaces. Even `42` and `(0, 42)` do not conflict.

**Every participant must request the same key for the same resource.** PostgreSQL does not associate the key with a table or row. A direct `INSERT` can bypass the lock.

## How long does the lock last?

| Scope       | Acquire an exclusive lock | When it is released                                         |
| ----------- | ------------------------- | ----------------------------------------------------------- |
| Transaction | `pg_advisory_xact_lock`   | Automatically at `COMMIT` or `ROLLBACK`                     |
| Session     | `pg_advisory_lock`        | On `pg_advisory_unlock` or when the PostgreSQL session ends |

Both functions wait if the key is busy. Their `pg_try_` variants return `false` immediately instead.

## Example 1. Serialize payment checks for one user

Under `READ COMMITTED`, take the lock before checking for an existing payment. This works even when the user has no payment row yet.

```sql
BEGIN;
SELECT pg_advisory_xact_lock(1, 42);
-- Check for a pending payment and insert one if none exists.
COMMIT;
```

A second request for user 42 waits at the lock call. Once the first transaction commits, the second request's next query can see the new payment.

## Example 2. Skip a report that is already running

Each worker tries to reserve report 42 before generating it.

```sql
SELECT pg_try_advisory_lock(2, 42);
```

If the result is `false`, skip this run. If it is `true`, generate the report and release the lock **on the same connection**, even if generation fails.

```sql
SELECT pg_advisory_unlock(2, 42);
```

A rollback leaves a session lock in place. With PgBouncer transaction pooling, use a transaction-level lock for work that fits in one transaction. The next transaction may run on a different PostgreSQL connection.
