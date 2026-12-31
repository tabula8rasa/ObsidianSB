---
title: "Oracle High Water Mark"
aliases:
  - "Oracle HWM"
  - "High Water Mark"
tags:
  - oracle
  - storage
  - postgresql
---

# Oracle High Water Mark

The **high water mark (HWM)** sets the upper limit of a full table scan within a [[Oracle_Data_Storage|segment]]. Deleting rows can leave that limit unchanged, so even an empty table can take time to scan.

## Which blocks does Oracle read?

Suppose the staging table `ORDERS_STAGE` has eight allocated data blocks. A load fills blocks 1–6, placing the HWM between blocks 6 and 7.

![[Pasted image 20261018145745.png|700]]

If you delete every row from blocks 4–6 and commit, the next full table scan can still read all six formatted blocks. It skips blocks 7–8. An index lookup can go directly to a matching row by its address, so the table's HWM does not determine how many blocks that lookup visits.

With **automatic segment space management (ASSM)**, Oracle also tracks a **low HWM**. All data blocks below it are formatted. Between the low HWM and the HWM, Oracle checks a bitmap and can skip unformatted blocks. A block emptied by `DELETE` is still formatted.

## Which operations move the boundary?

| Operation on a permanent heap table | Effect on space and the HWM |
| --- | --- |
| Conventional `INSERT` | Can reuse space in existing blocks. The HWM advances when the insert needs blocks beyond it. |
| Direct-path `INSERT` | Writes above the current HWM. When Oracle honors the `APPEND` hint, the load bypasses free space below the HWM. |
| `DELETE` | Makes space available for reuse and leaves the HWM in place. |
| `TRUNCATE TABLE` | Removes all rows and resets the HWM. This data definition language (DDL) statement commits implicitly. |
| `ALTER TABLE … SHRINK SPACE` | Compacts an eligible segment and can lower its HWM. The `COMPACT` phase alone leaves the HWM unchanged. |
| `ALTER TABLE … MOVE` | Builds a new segment with its own HWM. |

## Why repeated loads can slow down

A nightly job loads `ORDERS_STAGE` with `INSERT /*+ APPEND */`, commits, processes the batch, then deletes every row and commits again. Each direct-path load writes above the previous boundary. **The HWM can keep rising even when every batch has the same row count.**

If the job needs rollback, a conventional insert can reuse space left by the previous delete. If the entire table can be emptied and an implicit commit is acceptable, `TRUNCATE TABLE` resets the boundary before the next load.

## How PostgreSQL differs

A PostgreSQL sequential scan covers the physical pages of the relation. Both databases can retain space after a delete. PostgreSQL also leaves dead row versions in the heap until they can be reclaimed, for example by `VACUUM`.

An empty Oracle block below the HWM can add work to a scan even after every row is gone. Oracle uses [[Oracle_MVCC|undo records to reconstruct earlier versions]] for consistent reads.

[[00_Oracle_Index|Oracle interview guide]]
