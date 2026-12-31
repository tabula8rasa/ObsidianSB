---
title: "Oracle Quiz on Storage and Schema Objects"
aliases:
  - "Oracle Storage and Schema Objects Practice"
tags:
  - oracle
  - sql
  - interview
---

# Oracle Quiz on Storage and Schema Objects

Identify which objects survive a commit, what limits a full scan and how Oracle enforces constraints.

[[00_Oracle_Index|Oracle interview guide]]

## 37. Slow full scans

A full table scan stays slow after a large `DELETE`. Which explanation and remedy fit?

- A. `DELETE` raises the HWM, so run `ANALYZE`
- B. `DELETE` leaves the HWM in place. Consider `TRUNCATE`, `ALTER TABLE ... MOVE` or `SHRINK SPACE`
- C. A `COMMIT` alone lowers the HWM
- D. The index is damaged and needs rebuilding

> [!success]- Answer
> **B.** A scan can still visit empty blocks below the high water mark (HWM). `TRUNCATE` discards all remaining rows. To keep rows, evaluate `MOVE` or `SHRINK SPACE` and their prerequisites.

[[Oracle_Review_Objects#37. High water mark after DELETE|Review topic 37]]

## 38. Global temporary tables

Which statement describes an Oracle global temporary table?

- A. Its definition disappears at session end
- B. Every session sees the same data
- C. It exactly matches PostgreSQL’s `CREATE TEMP TABLE`
- D. Its definition persists and its private rows last for a transaction or session

> [!success]- Answer
> **D.** `ON COMMIT DELETE ROWS` clears rows at commit. `ON COMMIT PRESERVE ROWS` keeps them for the session.

[[Oracle_Review_Objects#38. Global temporary tables|Review topic 38]]

## 39. Private temporary tables

Which statement describes private temporary tables?

- A. They appeared in 12c and creation always commits
- B. Definitions persist across sessions
- C. Since 18c, definitions can last for a transaction or session. Creating a transaction-specific table does not commit
- D. All sessions see them

> [!success]- Answer
> **C.** The default name prefix is `ORA$PTT_`. The lifetime resembles PostgreSQL temporary objects. Creating a transaction-specific table with `ON COMMIT DROP DEFINITION` leaves the transaction open. Creating one with `ON COMMIT PRESERVE DEFINITION` commits implicitly. See [Oracle 19c CREATE TABLE](https://docs.oracle.com/en/database/oracle/oracle-database/19/sqlrf/CREATE-TABLE.html).

[[Oracle_Review_Objects#39. Private temporary tables|Review topic 39]]

## 40. Schema ownership

What does an Oracle schema correspond to?

- A. The collection of objects owned by a user of the same name
- B. A filesystem directory
- C. A pluggable database
- D. A tablespace

> [!success]- Answer
> **A.** A user owns the schema’s objects. A `PUBLIC SYNONYM` provides an alternative name, a database link reaches a remote database and a tablespace holds segments.

[[Oracle_Review_Objects#40. Schemas, synonyms and database links|Review topic 40]]

## 41. Dropped tables

How can you recover a table still in the recycle bin after `DROP TABLE` without `PURGE`?

- A. `ROLLBACK`
- B. `FLASHBACK TABLE ... TO BEFORE DROP`
- C. `UNDROP TABLE`
- D. Recovery is impossible

> [!success]- Answer
> **B.** Flashback Drop restores an eligible table. `PURGE` permanently removes it from the recycle bin.

[[Oracle_Review_Objects#41. Recycle bin and flashback|Review topic 41]]

## 42. Constraint states

Which state checks new changes without validating all historical rows?

- A. `ENABLE VALIDATE`
- B. `DISABLE NOVALIDATE`
- C. `RELY`
- D. `ENABLE NOVALIDATE`

> [!success]- Answer
> **D.** This helps when adding rules to large warehouse tables. `RELY` lets query rewrite trust a constraint under appropriate integrity settings. It does not enforce changes.

[[Oracle_Review_Objects#42. Constraints during a warehouse load|Review topic 42]]

## 43. Sequence order

What does a sequence with `CACHE` and `NOORDER` guarantee in Oracle Real Application Clusters (RAC)?

- A. No gaps
- B. Values reflect event chronology
- C. Gaps are possible and global ordering is not guaranteed
- D. Strict ordering across all instances

> [!success]- Answer
> **C.** Cached numbers can be lost, and different instances can issue numbers from different ranges. Use a separate attribute to record event chronology.

[[Oracle_Review_Objects#43. Sequence gaps and ordering|Review topic 43]]

## 44. Columnar compression

Which option is an Oracle compression or columnar storage mechanism?

- A. Hybrid Columnar Compression (HCC)
- B. AO/AOCO
- C. `VACUUM FULL`
- D. TOAST

> [!success]- Answer
> **A.** Oracle also offers Basic Table Compression, Advanced Row Compression and the In-Memory Column Store. Exadata Smart Scan offloads work to storage. AO and AOCO are Greenplum storage formats.

[[Oracle_Review_Objects#44. Compression and columnar processing|Review topic 44]]

## 45. Feature availability

Which statement about Oracle 19c licensing is accurate?

- A. The base license includes every option
- B. Partitioning, Advanced Compression and Database In-Memory have specific licensing conditions
- C. Only RAC can cost extra
- D. Licensing never affects storage choices

> [!success]- Answer
> **B.** Check the edition, deployment, hardware support and applicable terms before selecting a storage layout. Availability varies across configurations.

[[Oracle_Review_Objects#45. Options and licensing|Review topic 45]]
