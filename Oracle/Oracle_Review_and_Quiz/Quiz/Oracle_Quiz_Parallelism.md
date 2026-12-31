---
title: "Oracle Quiz on Parallel Execution and Memory"
aliases:
  - "Oracle Parallel Execution and Memory Practice"
tags:
  - oracle
  - sql
  - interview
---

# Oracle Quiz on Parallel Execution and Memory

Trace how parallel execution (PX) distributes work and identify where a query loses time to data movement or temporary storage.

[[00_Oracle_Index|Oracle interview guide]]

## 57. Greenplum comparison

Which Oracle plan operation corresponds to Greenplum’s `Gather Motion`?

- A. `PX SEND HASH`
- B. `PX SEND BROADCAST`
- C. `PX BLOCK ITERATOR`
- D. `PX SEND QC`

> [!success]- Answer
> **D.** `PX SEND QC` sends rows to the query coordinator (QC), analogous to the query dispatcher. `PX SEND HASH` resembles Redistribute Motion and `PX SEND BROADCAST` resembles Broadcast Motion.

[[Oracle_Review_Parallelism#57. From Greenplum Motion to Oracle PX|Review topic 57]]

## 58. Worker counts

With a degree of parallelism (DOP) of 8, how many PX workers can two concurrent server sets use?

- A. Exactly 8
- B. Up to 16 across both sets
- C. At most 4
- D. Always 64

> [!success]- Answer
> **B.** Each set can have eight workers. `PX COORDINATOR` directs the plan, `PX SEND` and `PX RECEIVE` move rows, and `PX BLOCK ITERATOR` distributes block ranges.

[[Oracle_Review_Parallelism#58. Degree of parallelism and worker count|Review topic 58]]

## 59. Uneven workload

One PX worker receives 80% of the data while the rest are idle. What should you investigate?

- A. Data skew. Check `V$PQ_TQSTAT` and consider `PQ_DISTRIBUTE`
- B. Insufficient process memory. Increase `PGA_AGGREGATE_TARGET`
- C. Too few workers. Increase DOP
- D. A deadlock. Restart the query

> [!success]- Answer
> **A.** `V$PQ_TQSTAT` reports rows and bytes transferred between workers. Increasing DOP alone can leave the same worker overloaded. Test an alternative distribution before choosing a hint.

[[Oracle_Review_Parallelism#59. Finding skew with V$PQ_TQSTAT|Review topic 59]]

## 60. Partition pruning

What does `PARTITION RANGE ALL` mean at that partition level?

- A. One partition is scanned
- B. Only a subset is scanned
- C. All partitions are candidates and none are pruned at this level
- D. Partitions are selected dynamically using `KEY`

> [!success]- Answer
> **C.** `SINGLE` selects one partition and `ITERATOR` can scan a subset. `PSTART` and `PSTOP` bound the range. `KEY` indicates runtime selection.

[[Oracle_Review_Parallelism#60. Partition pruning|Review topic 60]]

## 61. Partition-wise joins

When can Oracle join matching partitions directly without redistributing the full inputs?

- A. Tables reside in different tablespaces
- B. Both tables are compatibly partitioned on the join key
- C. Both tables are global temporary tables
- D. The query uses `USE_HASH`

> [!success]- Answer
> **B.** Compatible partition boundaries keep matching keys together. This is the same data locality concern Greenplum developers encounter.

[[Oracle_Review_Parallelism#61. Partition-wise joins|Review topic 61]]

## 62. Sorts and joins

Where does a dedicated server process normally allocate memory for sorts, hash joins and aggregations?

- A. Shared pool
- B. Buffer cache
- C. Undo
- D. A work area in the PGA

> [!success]- Answer
> **D.** The system global area (SGA) is shared by the instance. Each server process has a program global area (PGA). `PGA_AGGREGATE_TARGET` sets an overall target. Work that exceeds memory can spill to `TEMP`.

[[Oracle_Review_Parallelism#62. SGA, PGA and TEMP|Review topic 62]]

## 63. Work area modes

Which mode generally minimizes elapsed time for the same work area operation?

- A. `OPTIMAL` with all work in memory
- B. `ONE PASS`
- C. `MULTI-PASS`
- D. They perform identically

> [!success]- Answer
> **A.** Check `V$SQL_WORKAREA`. Additional passes increase disk I/O. `ORA-01652` can signal insufficient temporary space, and `ORA-04036` signals a PGA limit breach.

[[Oracle_Review_Parallelism#63. Diagnosing a hash join spill|Review topic 63]]

## 64. Resource allocation

Which component manages query priorities, CPU shares, parallel server limits and parallel statement queues?

- A. SQL Plan Management
- B. AWR
- C. Database Resource Manager
- D. PGA Advisor

> [!success]- Answer
> **C.** A resource plan assigns resources to consumer groups. Check `PARALLEL_SERVERS_TARGET` and `PARALLEL_DEGREE_POLICY` when investigating queues.

[[Oracle_Review_Parallelism#64. Database Resource Manager|Review topic 64]]
