---
title: "Table and Index Bloat in PostgreSQL"
aliases:
  - "PostgreSQL Bloat"
tags:
  - postgresql
  - databases
  - indexes
  - bloat
---

# Table and Index Bloat in PostgreSQL

**Bloat** is the excess disk space a table or index occupies beyond what its useful data requires. For example, deleting half the rows in a table can leave the file just as large and a full scan reading just as many pages.

## Why old row versions survive

PostgreSQL uses **multiversion concurrency control (MVCC)** to let transactions read consistent snapshots while other transactions change rows. A **snapshot** determines which row versions a transaction can see at a given point. Two readers with different snapshots can see different versions of the same row.

Consider one row as it passes through three operations. In this simplified example, no other transaction locks the row.

1. `INSERT` creates a row version. Its `xmin` records the transaction ID of the writer.
2. `UPDATE` creates a new version and marks the old one as superseded. Think of this as a delete paired with an insert. An earlier snapshot can still see the old version.
3. `DELETE` records the deleting transaction's ID in the current version's `xmax`. The bytes remain on the page until PostgreSQL can safely reclaim them.

![PostgreSQL row versions and their transaction IDs](https://habrastorage.org/r/w1560/getpro/habr/upload_files/d0e/f9e/ad3/d0ef9ead33829d0fbd9c88b116c574cc.png)

Each update needs space for a new version. PostgreSQL can reuse free space, so the file grows only when the available space cannot accommodate the write. Even an insert that later rolls back can leave space to reclaim.

## How indexes and scans are affected

Ordinary B-tree entries lack the heap row's `xmin` and `xmax` visibility fields. An index can retain references to several versions of the same logical row. An index scan may need to visit the table, also called the *heap*, to check which versions its snapshot can see.

| Resource or operation | Observable effect |
| --- | --- |
| Disk space | Table and index files can dwarf the live data. |
| Buffer cache | PostgreSQL caches whole pages. Sparse pages leave less room for other useful data. |
| Full scans | Scanning a table or index takes more page reads. |
| Indexed lookups | More entries can add a level to a B-tree and increase the work per lookup. |

## How PostgreSQL reuses space

- **Heap page pruning** can reclaim obsolete versions while a page is read or updated once no snapshot needs those versions. Later writes can use the space on that page.
- **B-tree page cleanup** can discard obsolete entries when a page runs out of room. This helps when successive versions of the same row have accumulated index entries.
- **Heap-only tuple (HOT) updates** can avoid creating new index entries. A common case is an update that leaves all indexed columns unchanged and fits the new version on the same heap page. A chain on that page connects the versions.
- **Routine vacuuming** with `VACUUM` cleans up across the table and its indexes. Most reclaimed space stays available for reuse within the relation.

Ordinary `VACUUM` can return space to the operating system by truncating a sufficiently large run of empty pages at the end of a table file. Truncation requires an exclusive lock. The original example describes a five-second window for obtaining it. That timing is implementation-specific.

## When a rewrite helps

If the table will grow again, reusable space can be valuable. If the goal is to return disk space to the operating system, consider a rewrite.

| Tool | What it does | Operational cost |
| --- | --- | --- |
| `VACUUM FULL` | Writes a compact table and rebuilds its indexes. | Blocks reads and writes throughout. Old and new copies coexist, so peak storage can approach twice the original size. Often practical for a small table with a maintenance window. |
| `CLUSTER` | Rewrites the table in the order of a chosen index and rebuilds indexes. | Also requires exclusive access and temporary disk space. Later writes can disturb the ordering. |
| [pg_repack](https://postgrespro.ru/docs/enterprise/17/app-pgrepack) | Reorganizes a table online, optionally ordering it by an index. The linked documentation covers Postgres Pro Enterprise. The project grew out of [pg_reorg](https://github.com/reorg/pg_reorg). | Most work runs alongside application traffic. Allow space for the copy and brief exclusive locks, including the final swap. |

A rewrite addresses accumulated bloat. The same workload can produce it again. See [[PostgreSQL_Bloat_Case_Study|how Avito changed its nightly archive workload after reclaiming space]].
