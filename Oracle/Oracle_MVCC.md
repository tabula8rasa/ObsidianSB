---
title: "Oracle Multiversion Concurrency Control"
aliases:
  - "Oracle MVCC"
  - "Oracle Read Consistency"
tags:
  - oracle
  - mvcc
  - transactions
  - postgresql
---

# Oracle Multiversion Concurrency Control

Oracle uses **multiversion concurrency control (MVCC)** to give a query a consistent view of the data while other sessions make changes. A **system change number (SCN)** identifies the snapshot, and **undo records** let Oracle reconstruct an earlier version of a data block when needed.

## Why a query can read the old price after a commit

Suppose the committed price of product `42` is `100`. Two sessions use the default isolation level, `READ COMMITTED`.

1. Session A starts a report that scans the products table. Its snapshot is at SCN `1000`.
2. Before the report reaches product `42`, session B updates its price to `120`. Oracle changes the row in its [[Oracle_Data_Storage|data block]] and records enough undo information to reverse the change.
3. Session B commits at SCN `1010`.
4. Session A reaches the block. The new price is too recent for the report. Oracle applies undo to a **consistent read (CR) copy** of the block. The report reads `100`, and the current block still holds `120`.

An ordinary consistent read can proceed without waiting for the writer to commit. The reader also leaves the writer free to update the row. A locking read such as `SELECT ... FOR UPDATE` can wait for a row lock.

## What a second query sees

Suppose session A repeats the report in the same transaction after B commits, with no further changes to the price.

| Isolation level | Snapshot | First report | Second report |
| --- | --- | --- | --- |
| `READ COMMITTED` (default) | A new snapshot for each statement | `100` | `120` |
| `SERIALIZABLE` | One snapshot for the transaction, plus its own changes | `100` | `100` |

If A uses `SERIALIZABLE` and then tries to update the row that B changed after A’s transaction began, Oracle can raise `ORA-08177`. Oracle has no separate `REPEATABLE READ` isolation level.

## How long an old snapshot remains usable

Oracle keeps undo for active transactions so it can roll them back. After a commit, Oracle can eventually reuse that space. The amount of history available to readers varies with the workload and the space available for undo.

`UNDO_RETENTION` sets a retention target. Under space pressure, Oracle can reuse committed undo earlier. Enabling `RETENTION GUARANTEE` on the undo tablespace protects unexpired undo, but writes can fail if Oracle runs out of space for new undo.

If the report reaches product `42` after Oracle has reused the undo it needs, Oracle can raise **`ORA-01555: snapshot too old`**. Returning `120` instead would mix data from different points in time.

## How Oracle and PostgreSQL handle old versions

| Question | Oracle | PostgreSQL |
| --- | --- | --- |
| What does an update leave behind? | An updated row and undo records for reconstructing earlier states | A new tuple version alongside the old one in the heap |
| How is space reclaimed? | Oracle automatically reuses eligible undo space. | `VACUUM` reclaims space from dead tuples when they are no longer needed. |
| What can a long-running snapshot cost? | A query can fail with `ORA-01555` if required undo is gone. | The snapshot can delay cleanup and contribute to table and index bloat. |

Oracle can still have empty blocks below the [[Oracle_HWM|high water mark]] after a large delete. Those blocks can make a scan expensive even when the undo for the deleted rows has already been reused.

[[00_Oracle_Index|Oracle interview guide]]
