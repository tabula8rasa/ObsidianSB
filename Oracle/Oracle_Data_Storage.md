---
title: "Oracle Data Storage"
aliases:
  - "Oracle Storage Hierarchy"
  - "Oracle Blocks, Extents, and Segments"
tags:
  - oracle
  - storage
  - postgresql
---

# Oracle Data Storage

Oracle stores rows in **data blocks** and allocates blocks to a **segment** in groups called **extents**. A segment can span several datafiles in one tablespace, but each extent fits entirely inside one datafile.

For example, the `ORDERS` table and its `ORDERS_IDX` index can share a file called `users01.dbf`. Each has its own segment and owns different extents in that file.

## What each storage unit represents

| Unit | Role |
| --- | --- |
| Tablespace | Logical container for segments. One or more datafiles provide storage for a permanent tablespace such as `USERS`. |
| Datafile | Physical file, often named with a `.dbf` extension. It holds many blocks and can contain extents from different segments. |
| Segment | Space allocated to an object such as a heap table, an index, or an individual partition. It consists of one or more extents. |
| Extent | A run of consecutive blocks in a single datafile allocated to one segment. |
| Data block | Oracle’s smallest logical storage unit. A common size is 8 KiB, though the size is configurable. |
| Row piece | The part of a row stored in a block. A single piece can hold the whole row. |

![[Oracle Storage Hierarchy and PostgreSQL Page Comparison.png|900]]
## How one table spans two files

Follow the **segment** to find which blocks belong to an object. Follow the **datafile** to see where those blocks reside.

- Logical ownership follows `tablespace → segment → extent → data block → row piece`.
- Physical placement follows `tablespace → datafile → extent → data block`.

```text
USERS tablespace
├── users01.dbf
│   ├── Extent A → ORDERS table segment
│   │   ├── Block 1 (8 KiB)
│   │   ├── Block 2 (8 KiB)
│   │   └── ...
│   └── Extent B → ORDERS_IDX index segment
│       ├── Block 1 (8 KiB)
│       └── ...
└── users02.dbf
    └── Extent C → ORDERS table segment
        ├── Block 1 (8 KiB)
        └── ...
```

The block numbers above count from the start of each extent. Extents A and C belong to the same table segment even though they reside in different files. Extents A and B share a file but belong to different segments.

![[Pasted image 20261018150404.png|800]]

*Inside `users01.dbf`, the diagram shows four blocks for the table and three for the index. The small sizes illustrate the layout.*

## Why Oracle allocates extents

When `ORDERS` runs out of usable space, Oracle can allocate extent C in `users02.dbf`. Allocating a group of blocks at once reduces the work needed to track free space.

Suppose C is 1 MiB and each block is 8 KiB. Oracle allocates **128 blocks** in one operation because $1{,}024 / 8 = 128$. The extent size can vary. Block headers and other metadata take up some of this space.

## How Oracle compares with PostgreSQL

| Question | PostgreSQL | Oracle |
| --- | --- | --- |
| What holds rows? | Page | Data block |
| What sits inside it? | Heap tuple | One or more row pieces |
| How does storage map to files? | A relation has its own files. | A segment can span datafiles, and multiple segments can share a file. |
| What corresponds to an Oracle extent? | No direct equivalent in heap storage | A contiguous group of blocks allocated to a segment |
| How can a query locate a heap row physically? | `ctid` identifies a tuple version. | `ROWID` identifies a row location. |
| How can a reader see data from before an update? | Older tuple versions remain in the heap until they can be reclaimed. | Oracle uses [[Oracle_MVCC\|undo records to reconstruct an earlier block image]]. |

## Why an empty table can still take time to scan

The [[Oracle_HWM|high water mark (HWM)]] tracks how far a segment has been used. For a partitioned table, each partition with its own segment has its own HWM.

- After `DELETE FROM orders`, the table can be empty while its HWM stays in place. A full table scan may still read formatted blocks below that boundary.
- `TRUNCATE TABLE orders` resets the HWM for the affected table segment.

To explain a large scan after a deletion, check how much of the segment Oracle may still need to read. The current row count alone cannot tell you that.

[[00_Oracle_Index|Oracle interview guide]]
