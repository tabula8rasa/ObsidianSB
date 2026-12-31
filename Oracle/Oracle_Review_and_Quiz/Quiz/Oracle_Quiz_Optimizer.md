---
title: "Oracle Quiz on Execution Plans and Indexes"
aliases:
  - "Oracle Execution Plans and Indexes Practice"
tags:
  - oracle
  - sql
  - interview
---

# Oracle Quiz on Execution Plans and Indexes

Read a plan, distinguish estimates from measured row counts and explain why two executions can use different plans.

[[00_Oracle_Index|Oracle interview guide]]

## 46. Hint syntax

What happens if the optimizer hint name contains a typo?

- A. An Oracle error stops the query
- B. A warning appears in `alert.log`
- C. The optimizer rejects the query
- D. Oracle silently ignores the hint

> [!success]- Answer
> **D.** Oracle normally ignores the unknown hint and runs the SQL. Place `/*+ ... */` immediately after `SELECT`, `INSERT`, `UPDATE`, `MERGE` or `DELETE`.

[[Oracle_Review_Optimizer#46. Where hints belong|Review topic 46]]

## 47. Insert hints

Which hint requests direct-path loading for `INSERT ... SELECT`?

- A. `PARALLEL`
- B. `FULL`
- C. `APPEND`
- D. `NO_MERGE`

> [!success]- Answer
> **C.** `APPEND` requests direct path when eligible. Other hints to recognize include `USE_HASH`, `USE_NL`, `USE_MERGE`, `LEADING`, `MATERIALIZE`, `INLINE`, `PUSH_PRED`, `CARDINALITY`, `DYNAMIC_SAMPLING` and `GATHER_PLAN_STATISTICS`. Some are undocumented.

[[Oracle_Review_Optimizer#47. Which hint affects which decision?|Review topic 47]]

## 48. Parallel writes

Which session command enables parallel data manipulation language (DML) for `INSERT /*+ APPEND PARALLEL(t 8) */` in Oracle 19c?

- A. `ALTER SESSION ENABLE PARALLEL DML`
- B. The `PARALLEL` hint alone suffices
- C. Parallel DML is enabled by default
- D. Specify `NOLOGGING`

> [!success]- Answer
> **A.** The operation must also qualify for parallel execution. After a direct-path insert, reading that table in the same transaction can raise `ORA-12838`. End the transaction first.

[[Oracle_Review_Optimizer#48. Direct-path loads and parallel DML|Review topic 48]]

## 49. Estimated and actual rows

Which call shows E-Rows and A-Rows for the last execution when runtime statistics were collected?

- A. `EXPLAIN PLAN FOR` + `DBMS_XPLAN.DISPLAY`
- B. `DBMS_XPLAN.DISPLAY_CURSOR(NULL, NULL, 'ALLSTATS LAST')`
- C. `V$SESSION`
- D. `TKPROF`

> [!success]- Answer
> **B.** Compare estimated and actual row counts to locate a cardinality error. Collect execution statistics with `GATHER_PLAN_STATISTICS` or appropriate session settings.

[[Oracle_Review_Optimizer#49. EXPLAIN PLAN and ALLSTATS LAST|Review topic 49]]

## 50. Tracing a session

Which pair captures a session trace and formats the result?

- A. `V$SQL` and `V$SESSION`
- B. AWR and ASH
- C. SQL Profile and SQL Plan Management
- D. Event 10046 and TKPROF

> [!success]- Answer
> **D.** Event 10046 records the trace and TKPROF formats it. For monitoring, consider SQL Monitor, Automatic Workload Repository (AWR), Active Session History (ASH), `V$SQL`, `V$SESSION` and `V$SESSION_LONGOPS` where available and licensed.

[[Oracle_Review_Optimizer#50. Monitoring and tracing|Review topic 50]]

## 51. Plan stability

Which mechanism lets you retain a proven execution plan?

- A. SQL plan baseline (SPM)
- B. `DBMS_STATS`
- C. `PGA_AGGREGATE_TARGET`
- D. Materialized view log

> [!success]- Answer
> **A.** SQL Plan Management (SPM) manages accepted plans. SQL Tuning Advisor may recommend a SQL profile to improve estimates.

[[Oracle_Review_Optimizer#51. Managing execution plans|Review topic 51]]

## 52. Optimizer statistics

Which Oracle interface should you use to collect table statistics for the optimizer?

- A. `ANALYZE TABLE`
- B. `VACUUM ANALYZE`
- C. `DBMS_STATS.GATHER_TABLE_STATS`
- D. `UPDATE STATISTICS`

> [!success]- Answer
> **C.** `degree` controls parallelism and `method_opt` controls column statistics and histograms. Extended statistics can capture correlations across columns.

[[Oracle_Review_Optimizer#52. DBMS_STATS|Review topic 52]]

## 53. Parsing and binds

Why can varying literals hurt performance compared with bind variables?

- A. Indexes become unavailable
- B. Only security is affected
- C. Temporary space use always increases
- D. Each distinct SQL text can require a hard parse and occupy shared pool space

> [!success]- Answer
> **D.** A hard parse builds a plan. A soft parse reuses a compatible cursor. `CURSOR_SHARING` influences reuse, and bind peeking can influence plan selection.

[[Oracle_Review_Optimizer#53. Bind variables and parsing|Review topic 53]]

## 54. Adaptive cursor sharing

What can adaptive cursor sharing do?

- A. Force one plan for every execution
- B. Allow child cursors with different plans under one `SQL_ID` depending on bind selectivity
- C. Transfer cursors between cluster instances
- D. Cache query results

> [!success]- Answer
> **B.** In `V$SQL`, compare `IS_BIND_SENSITIVE`, `IS_BIND_AWARE`, `CHILD_NUMBER` and `PLAN_HASH_VALUE`. Inspect `V$SQL_SHARED_CURSOR` for reasons cursors were not shared.

[[Oracle_Review_Optimizer#54. Adaptive cursor sharing|Review topic 54]]

## 55. Warehouse indexes

Which index is common on low-cardinality columns in read-heavy data warehouses?

- A. Bitmap
- B. Reverse key
- C. Index-organized table
- D. Function-based

> [!success]- Answer
> **A.** Bitmap indexes can combine filters efficiently. Also distinguish B-tree, function-based, local, global and invisible indexes. An index-organized table (IOT) stores rows in a primary key index.

[[Oracle_Review_Optimizer#55. Index choices|Review topic 55]]

## 56. Clustering factor

An index’s `CLUSTERING_FACTOR` is near the table’s row count, far above its block count. What does that suggest?

- A. The index is ideal
- B. The index is corrupt
- C. Key order matches row placement poorly, causing frequent block switches
- D. Always increase `BLEVEL`

> [!success]- Answer
> **C.** A value near the block count suggests that nearby keys usually lead to the same table blocks.

[[Oracle_Review_Optimizer#56. Why a selective B-tree can still cost too much|Review topic 56]]
