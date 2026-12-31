---
title: "Oracle Transactions and Locking"
aliases:
  - "Oracle isolation and row locks"
tags:
  - oracle
  - sql
  - interview
---

# Oracle Transactions and Locking

Two queries in one transaction can see different committed data. In Oracle's default `READ COMMITTED` mode, **each statement gets its own snapshot**.

[[00_Oracle_Index|Oracle interview guide]]

## 31. DDL and implicit commits

With ordinary permanent tables, Oracle commits pending changes before syntactically valid data definition language (DDL) statements and commits again after success. Even a failed `CREATE TABLE` can leave an earlier update committed. PostgreSQL generally lets you roll back `CREATE` and `DROP` in a transaction.

[[Oracle_Quiz_Transactions#31. Transaction boundaries|Try question 31]]

## 32. DML and client autocommit

With client autocommit off, an `UPDATE` remains invisible to other sessions until commit. Data manipulation language (DML) statements do not commit automatically at the database level.

[[Oracle_Quiz_Transactions#32. Concurrent readers|Try question 32]]

## 33. Undo and ORA-01555

Oracle implements [[Oracle_MVCC|multiversion concurrency control (MVCC)]] by reconstructing older block images from undo. PostgreSQL keeps successive row versions in the heap. Oracle avoids that specific source of heap bloat and needs no equivalent `VACUUM` for old heap versions. A long query can still fail with `ORA-01555` (snapshot too old) if Oracle reuses required undo.

[[Oracle_Quiz_Transactions#33. Row versions|Try question 33]]

## 34. Which isolation levels exist?

| Setting | PostgreSQL | Oracle |
| --- | --- | --- |
| `READ COMMITTED` | Yes | Yes |
| `REPEATABLE READ` | Yes | No |
| `SERIALIZABLE` | Yes | Yes |
| Read-only transaction | Yes | Yes |

Read-only is an access mode. Identical isolation names across databases do not guarantee identical conflict handling.

[[Oracle_Quiz_Transactions#34. Isolation levels|Try question 34]]

## 35. One snapshot for a report

In Oracle, `SERIALIZABLE` provides a transaction snapshot and lets the transaction see its own writes. Conflicting writes can raise `ORA-08177: can't serialize access for this transaction`. For a report, start a read-only transaction before the first query.

```sql
SET TRANSACTION READ ONLY;

SELECT COUNT(*) FROM orders;
SELECT SUM(amount) FROM orders;

COMMIT;
```

Both totals describe the same snapshot, even if another session commits an order between queries.

[[Oracle_Quiz_Transactions#35. Snapshot scope|Try question 35]]

## 36. FOR UPDATE, NOWAIT, WAIT and SKIP LOCKED

For a queue of extract, transform and load (ETL) tasks, workers can skip rows already locked by other workers.

```sql
SELECT *
FROM etl_tasks
WHERE status = 'NEW'
FOR UPDATE SKIP LOCKED;
```

| Clause or error | Behavior |
| --- | --- |
| `FOR UPDATE NOWAIT` | Fail immediately on a conflicting row lock |
| `FOR UPDATE WAIT 5` | Wait up to five seconds for a row lock |
| `ORA-00054` | Resource busy, for example with `NOWAIT` |
| `ORA-00060` | Oracle detected a deadlock |

`SKIP LOCKED` alone provides no retry guarantee. Track task states, limit each worker's batch and ensure that retrying a task is safe.

[[Oracle_Quiz_Transactions#36. Concurrent workers|Try question 36]]
