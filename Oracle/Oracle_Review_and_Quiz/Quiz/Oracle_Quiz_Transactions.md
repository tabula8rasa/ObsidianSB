---
title: "Oracle Quiz on Transactions and Locks"
aliases:
  - "Oracle Transactions and Locks Practice"
tags:
  - oracle
  - sql
  - interview
---

# Oracle Quiz on Transactions and Locks

Predict what other sessions see, which changes survive a rollback and when a worker waits for a lock.

[[00_Oracle_Index|Oracle interview guide]]

## 31. Transaction boundaries

An uncommitted `UPDATE` is followed by a valid `CREATE TABLE` for a permanent table. What happens to the update?

- A. It rolls back
- B. It remains pending and rolls back with the DDL
- C. Oracle implicitly commits it
- D. The pending update makes `CREATE TABLE` fail

> [!success]- Answer
> **C.** Oracle commits pending changes before ordinary data definition language (DDL) statements. A later rollback cannot undo a successful permanent `CREATE TABLE` or `DROP TABLE`. PostgreSQL allows transactional rollback for these operations.

[[Oracle_Review_Transactions#31. DDL and implicit commits|Review topic 31]]

## 32. Concurrent readers

With client autocommit off, what does another session’s ordinary `SELECT` see after an uncommitted `UPDATE`?

- A. The old committed data
- B. The uncommitted data
- C. Rows blocked for reading
- D. `ORA-00054`

> [!success]- Answer
> **A.** Oracle reconstructs a consistent snapshot. An ordinary reader can see the committed version without waiting for the writer.

[[Oracle_Review_Transactions#32. DML and client autocommit|Review topic 32]]

## 33. Row versions

What supports Oracle multiversion concurrency control (MVCC), and which error can a long query encounter?

- A. Heap versions and `ORA-00060`
- B. Heap versions and `ORA-01555`
- C. Undo and `ORA-00060`
- D. Undo and `ORA-01555` (snapshot too old)

> [!success]- Answer
> **D.** Oracle reconstructs earlier versions from undo. If required undo is gone, the snapshot is too old. This avoids PostgreSQL-style dead tuple cleanup with `VACUUM`, though segments can still have unused space.

[[Oracle_Review_Transactions#33. Undo and ORA-01555|Review topic 33]]

## 34. Isolation levels

Which PostgreSQL isolation level has no Oracle setting of the same name?

- A. `READ COMMITTED`
- B. `REPEATABLE READ`
- C. `SERIALIZABLE`
- D. Oracle supports none of these

> [!success]- Answer
> **B.** Oracle offers `READ COMMITTED` and `SERIALIZABLE` isolation, plus a `READ ONLY` transaction mode.

[[Oracle_Review_Transactions#34. Which isolation levels exist?|Review topic 34]]

## 35. Snapshot scope

Which statement describes Oracle read consistency?

- A. `READ COMMITTED` uses a transaction snapshot and can raise `ORA-01555`
- B. `READ COMMITTED` uses a transaction snapshot and can raise `ORA-00060`
- C. `READ COMMITTED` uses statement snapshots and `SERIALIZABLE` can raise `ORA-08177`
- D. `READ COMMITTED` uses statement snapshots and only `READ ONLY` raises `ORA-08177`

> [!success]- Answer
> **C.** `SET TRANSACTION READ ONLY` fixes a snapshot for the entire read-only transaction. A serializable writer can encounter `ORA-08177` after a concurrent change.

[[Oracle_Review_Transactions#35. One snapshot for a report|Review topic 35]]

## 36. Concurrent workers

Which clause lets multiple data loading workers take available tasks while bypassing locked queue rows?

- A. `FOR UPDATE SKIP LOCKED`
- B. `FOR UPDATE NOWAIT`
- C. `FOR UPDATE WAIT 5`
- D. `LOCK TABLE ... IN EXCLUSIVE MODE`

> [!success]- Answer
> **A.** For a conflicting row lock, `NOWAIT` raises `ORA-00054` immediately and `WAIT 5` waits up to five seconds. A deadlock raises `ORA-00060`. With `SKIP LOCKED`, still track task state and handle retries safely.

[[Oracle_Review_Transactions#36. FOR UPDATE, NOWAIT, WAIT and SKIP LOCKED|Review topic 36]]
