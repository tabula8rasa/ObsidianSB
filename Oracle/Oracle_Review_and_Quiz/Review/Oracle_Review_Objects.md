---
title: "Oracle Storage and Schema Objects"
aliases:
  - "Oracle temporary tables and constraints"
tags:
  - oracle
  - sql
  - interview
---

# Oracle Storage and Schema Objects

A table definition, the rows it holds and the space it occupies have separate lifetimes. After a large `DELETE`, the row count can fall while the cost of a full scan stays high.

[[00_Oracle_Index|Oracle interview guide]]

## 37. High water mark after DELETE

`DELETE` leaves the [[Oracle_HWM|high water mark (HWM)]] in place. A full scan can still visit many empty blocks. `TRUNCATE` resets the mark but removes all rows. To retain remaining rows, evaluate `ALTER TABLE ... MOVE` or `SHRINK SPACE` and check locking, index and row movement requirements.

[[Oracle_Quiz_Objects#37. Slow full scans|Try question 37]]

## 38. Global temporary tables

A global temporary table (GTT) has a persistent, shared definition. Every session sees its own data. Choose the row lifetime when defining the table.

| Clause | What survives a commit? |
| --- | --- |
| `ON COMMIT DELETE ROWS` | The definition |
| `ON COMMIT PRESERVE ROWS` | The definition and the session's rows until disconnect |

PostgreSQL `CREATE TEMP TABLE` gives the session its own temporary definition.

[[Oracle_Quiz_Objects#38. Global temporary tables|Try question 38]]

## 39. Private temporary tables

From 18c, a private temporary table has a session-private definition, closer to a PostgreSQL temporary table.

```sql
CREATE PRIVATE TEMPORARY TABLE
ORA$PTT_WORK (ID NUMBER)
ON COMMIT DROP DEFINITION;
```

**Creating this transaction-scoped table does not commit earlier work.** Its definition disappears when the transaction ends. Creating the session-scoped variant with `ON COMMIT PRESERVE DEFINITION` issues an implicit commit. See [Oracle's temporary table rules](https://docs.oracle.com/en/database/oracle/oracle-database/19/sqlrf/CREATE-TABLE.html).

[[Oracle_Quiz_Objects#39. Private temporary tables|Try question 39]]

## 40. Schemas, synonyms and database links

Each user owns a schema with the same name. A `PUBLIC SYNONYM` gives an object a shared alias without granting access. A database link lets a query reference a remote object such as `orders@remote_db`. A [[Oracle_Data_Storage|tablespace]] determines where segments can allocate space.

[[Oracle_Quiz_Objects#40. Schema ownership|Try question 40]]

## 41. Recycle bin and flashback

With the recycle bin enabled, eligible tables dropped without `PURGE` can be recovered with `FLASHBACK TABLE ... TO BEFORE DROP` while their contents remain available. **`PURGE` removes this recovery option.**

[[Oracle_Quiz_Objects#41. Dropped tables|Try question 41]]

## 42. Constraints during a warehouse load

| State | Existing rows | New changes |
| --- | --- | --- |
| `ENABLE VALIDATE` | Checked | Enforced |
| `ENABLE NOVALIDATE` | May contain violations | Enforced |
| `DISABLE NOVALIDATE` | Unverified | Unenforced |

`ENABLE NOVALIDATE` allows enforcement on new changes before validating a large history. `RELY` can let query rewrite trust a declared constraint in permitted integrity modes. It performs no validation itself.

[[Oracle_Quiz_Objects#42. Constraint states|Try question 42]]

## 43. Sequence gaps and ordering

`CACHE` preallocates sequence values for speed. An instance failure can lose unused values. `NOCACHE` still permits gaps from rollbacks.

`ORDER` requests generation in request order. With `NOORDER`, different Real Application Clusters (RAC) instances can issue values out of global order. **A sequence value cannot prove commit order.**

[[Oracle_Quiz_Objects#43. Sequence order|Try question 43]]

## 44. Compression and columnar processing

Greenplum offers append-optimized row and column storage (AO and AOCO). In Oracle, distinguish the mechanisms by where they operate.

| Mechanism | Purpose |
| --- | --- |
| Basic Table Compression, Advanced Row Compression | Compress row data on storage |
| Hybrid Columnar Compression (HCC) | Group values by column within compression units on supported storage |
| In-Memory Column Store | Keep a columnar copy in memory for analytics |
| Exadata Smart Scan | Offload eligible work to storage servers |

[[Oracle_Quiz_Objects#44. Columnar compression|Try question 44]]

## 45. Options and licensing

For Oracle 19c, check edition, deployment, hardware and license terms separately for Partitioning, Advanced Compression and Database In-Memory before relying on them in a design.

[[Oracle_Quiz_Objects#45. Feature availability|Try question 45]]
