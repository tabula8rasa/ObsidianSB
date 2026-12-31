---
title: "Oracle Interview Scenarios"
aliases:
  - "Oracle troubleshooting interview questions"
tags:
  - oracle
  - sql
  - interview
---

# Oracle Interview Scenarios

Practice giving a short answer and naming one observation that would confirm it. For a slow query, for example, describe the plan step you would inspect first.

[[00_Oracle_Index|Oracle interview guide]]

## 89. How would you load 100 million rows quickly?

Load a staging table, validate it and use [[Oracle_Review_ETL#66. EXCHANGE PARTITION and global indexes|partition exchange]] when the target layout permits it. Test `INSERT /*+ APPEND PARALLEL */` with parallel DML enabled. Compare index maintenance during loading with disabling eligible indexes and rebuilding afterward. Protect uniqueness and check backup and standby requirements before using `NOLOGGING`.

[[Oracle_Quiz_Scenarios#89. Loading 100 million rows|Try question 89]] · [[Oracle_Review_Optimizer#48. Direct-path loads and parallel DML|Direct-path inserts]] · [[Oracle_Review_ETL#66. EXCHANGE PARTITION and global indexes|Partition exchange]] · [[Oracle_Review_Architecture#88. NOLOGGING and recovery|Recovery after a load]]

## 90. Why did a query suddenly slow down?

1. Check the freshness of optimizer statistics and whether the data distribution changed.

2. Inspect `ALLSTATS LAST` for the first large discrepancy between estimated and actual rows, accounting for repeated starts.

3. Compare current and earlier plans. Check bind peeking, child cursors and SQL plan baselines.

[[Oracle_Quiz_Scenarios#90. A sudden slowdown|Try question 90]] · [[Oracle_Review_Optimizer#49. EXPLAIN PLAN and ALLSTATS LAST|Actual row counts]] · [[Oracle_Review_Optimizer#52. DBMS_STATS|Statistics]] · [[Oracle_Review_Optimizer#54. Adaptive cursor sharing|Bind-sensitive plans]]

## 91. How do TRUNCATE and DELETE differ?

On a permanent heap table, `DELETE` can filter rows, records row-level undo, supports rollback before commit and leaves the high water mark in place. `TRUNCATE` removes all rows, implicitly commits and resets the high water mark. It avoids per-row undo, although metadata changes can still generate undo.

[[Oracle_Quiz_Scenarios#91. Removing every row|Try question 91]] · [[Oracle_Review_Transactions#31. DDL and implicit commits|Implicit commits]] · [[Oracle_Review_Objects#37. High water mark after DELETE|Scan boundaries]]

## 92. How does Oracle MVCC differ from PostgreSQL?

PostgreSQL keeps successive row versions in the heap and uses vacuum to reclaim dead versions. Oracle uses undo for [[Oracle_MVCC|multiversion concurrency control (MVCC)]]. If required undo disappears, a long reader can fail with `ORA-01555`.

[[Oracle_Quiz_Scenarios#92. Consistent reads|Try question 92]] · [[Oracle_Review_Transactions#33. Undo and ORA-01555|Undo retention]] · [[Oracle_Review_Transactions#34. Which isolation levels exist?|Isolation levels]]

## 93. How do you implement an upsert?

Use [[Oracle_Review_DML#14. Upserts with MERGE|MERGE]] and specify the match key. If `ORA-30926` occurs, test whether two source rows update one target row. Correct the join or choose one source row per key using a deterministic business rule.

[[Oracle_Quiz_Scenarios#93. Upsert failures|Try question 93]] · [[Oracle_Review_DML#14. Upserts with MERGE|MERGE syntax]] · [[Oracle_Review_Errors#81. SQL and load failures|ORA-30926]]

## 94. Why did two SELECT statements return different results?

Under `READ COMMITTED` the snapshot belongs to the statement. If another session commits an insert between two counts, the second count can be higher. For a stable multi-query report, begin a read-only transaction before either query.

[[Oracle_Quiz_Scenarios#94. Changing results|Try question 94]] · [[Oracle_Review_Transactions#35. One snapshot for a report|Snapshot timing]] · [[Oracle_Review_Transactions#36. FOR UPDATE, NOWAIT, WAIT and SKIP LOCKED|Row locks]]

## 95. Why is a join of two 500-million-row tables slow?

Partitioning alone cannot guarantee a local join. Check partition compatibility on the join key, the actual partitions read and whether Oracle used a partition-wise join. Then inspect [[Oracle_Review_Parallelism#59. Finding skew with V$PQ_TQSTAT|rows and bytes per worker]] for skew and redistribution costs.

[[Oracle_Quiz_Scenarios#95. Joining large tables|Try question 95]] · [[Oracle_Review_Parallelism#59. Finding skew with V$PQ_TQSTAT|Data skew]] · [[Oracle_Review_Parallelism#60. Partition pruning|Pruning]] · [[Oracle_Review_Parallelism#61. Partition-wise joins|Partition-wise joins]]

## 96. Should you transfer 100 million remote rows?

If the consumer needs only totals, aggregate remotely and transfer the smaller result when possible. Compare the bytes transferred and inspect the remote SQL to confirm where aggregation ran. `DRIVING_SITE` can influence placement in a distributed query.

[[Oracle_Quiz_Scenarios#96. Remote aggregation|Try question 96]] · [[Oracle_Review_Architecture#86. Distributed queries and commits|Choosing the execution site]]
