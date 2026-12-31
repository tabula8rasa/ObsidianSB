---
title: "Oracle Optimizer Hints and Execution Plans"
aliases:
  - "Oracle DBMS_XPLAN and cursor sharing"
tags:
  - oracle
  - sql
  - interview
---

# Oracle Optimizer Hints and Execution Plans

To diagnose a slow query, compare the optimizer's row estimates with the rows each step actually produced. A large discrepancy early in the plan can explain a poor join choice later.

[[00_Oracle_Index|Oracle interview guide]]

## 46. Where hints belong

Put a hint comment immediately after `SELECT`, `INSERT`, `UPDATE`, `MERGE` or `DELETE`. Refer to table aliases exactly as they appear in the query.

```sql
SELECT /*+ PARALLEL(t 8) FULL(t) USE_HASH(t d) LEADING(d t) */ ...
```

Oracle can ignore invalid, conflicting or inapplicable hints silently. Check the executed plan and hint report before claiming a hint took effect.

[[Oracle_Quiz_Optimizer#46. Hint syntax|Try question 46]]

## 47. Which hint affects which decision?

| Decision | Hints |
| --- | --- |
| Parallel execution | `PARALLEL` |
| Access path | `FULL`, `INDEX`, `NO_INDEX` |
| Join method | `USE_HASH`, `USE_NL`, `USE_MERGE` |
| Join order | `LEADING`, `ORDERED` |
| Direct-path insert | `APPEND` |
| Common table expression handling | `MATERIALIZE`, `INLINE` |
| View merging and predicate pushing | `NO_MERGE`, `PUSH_PRED` |
| Row estimates and sampling | `CARDINALITY`, `DYNAMIC_SAMPLING` |
| Runtime statistics | `GATHER_PLAN_STATISTICS` |

Undocumented hints such as `MATERIALIZE` and `INLINE` can change between releases.

[[Oracle_Quiz_Optimizer#47. Insert hints|Try question 47]]

## 48. Direct-path loads and parallel DML

In Oracle 19c, parallel data manipulation language (DML) is disabled by default. Enable it separately from parallel query. This template commits pending changes in the session.

```sql
ALTER SESSION ENABLE PARALLEL DML;
INSERT /*+ APPEND PARALLEL(t 8) */ INTO t SELECT ... ;
COMMIT;  -- In 19c, end the transaction before reading t again (ORA-12838).
```

`APPEND` requests a direct-path insert. After direct-path insert or parallel modification in 19c, accessing the same object again before ending the transaction can raise `ORA-12838`. Consider the recovery implications of [[Oracle_Review_Architecture#88. NOLOGGING and recovery|NOLOGGING]] separately.

[[Oracle_Quiz_Optimizer#48. Parallel writes|Try question 48]]

## 49. EXPLAIN PLAN and ALLSTATS LAST

`EXPLAIN PLAN FOR ...` and `DBMS_XPLAN.DISPLAY` show an estimated plan. To inspect an execution, run the statement with `GATHER_PLAN_STATISTICS` or appropriate statistics collection enabled, then inspect its cursor.

```sql
SELECT *
FROM TABLE(DBMS_XPLAN.DISPLAY_CURSOR(NULL, NULL, 'ALLSTATS LAST'));
```

Compare estimated rows (`E-Rows`) with actual rows (`A-Rows`). For repeated operations, compare the per-start estimate with `A-Rows` divided by `Starts` when `Starts` is positive.

[[Oracle_Quiz_Optimizer#49. Estimated and actual rows|Try question 49]]

## 50. Monitoring and tracing

- Inspect SQL and current activity with `V$SQL`, `V$SESSION` and `V$SESSION_LONGOPS`.
- Where licensed, use SQL Monitor for an execution, Automatic Workload Repository (AWR) reports for history and Active Session History (ASH) for sampled activity.
- Use a 10046 trace and `TKPROF` for detailed execution and wait analysis.

[[Oracle_Quiz_Optimizer#50. Tracing a session|Try question 50]]

## 51. Managing execution plans

A SQL profile supplies corrections to optimizer estimates. A SQL plan baseline in SQL Plan Management (SPM) controls accepted plans. SQL Tuning Advisor can recommend changes such as a profile.

[[Oracle_Quiz_Optimizer#51. Plan stability|Try question 51]]

## 52. DBMS_STATS

Gather optimizer statistics with `DBMS_STATS.GATHER_TABLE_STATS(..., degree => 8, method_opt => ...)` in place of legacy `ANALYZE`. Histograms capture uneven distributions within a column. Extended statistics can describe correlated columns or expressions.

[[Oracle_Quiz_Optimizer#52. Optimizer statistics|Try question 52]]

## 53. Bind variables and parsing

A hard parse builds a plan. A soft parse can reuse a compatible cursor in the shared pool. Varying literals in otherwise identical SQL can drive up hard parsing. Check bind usage and `CURSOR_SHARING`. With bind peeking, the optimizer can use the initial bind value when selecting a plan.

[[Oracle_Quiz_Optimizer#53. Parsing and binds|Try question 53]]

## 54. Adaptive cursor sharing

```sql
SELECT *
FROM orders
WHERE customer_id = :customer_id;
```

A customer with 10 orders may favor an index range scan. For 10 million orders a full scan may cost less. Adaptive cursor sharing lets one `SQL_ID` use different child cursors for different bind selectivities.

Check `IS_BIND_SENSITIVE` and `IS_BIND_AWARE` in `V$SQL`, compare `CHILD_NUMBER` and `PLAN_HASH_VALUE`, then inspect `V$SQL_SHARED_CURSOR` for reasons a cursor was not shared.

[[Oracle_Quiz_Optimizer#54. Adaptive cursor sharing|Try question 54]]

## 55. Index choices

- Start with a B-tree for equality or range lookups. Bitmap indexes can suit read-heavy warehouses.
- Use a function-based index for a matching expression. Invisible indexes let you test plan behavior while maintaining the index.
- For partitioned tables, compare local indexes aligned with table partitions and global indexes that can span them.
- An index-organized table (IOT) stores row data in a primary-key B-tree.

[[Oracle_Quiz_Optimizer#55. Warehouse indexes|Try question 55]]

## 56. Why a selective B-tree can still cost too much

`CLUSTERING_FACTOR` describes how often an index-order traversal changes table blocks. A value near the block count suggests locality. A value near the row count suggests many block visits.

Check `BLEVEL` for tree depth, `LEAF_BLOCKS` for leaf count and `TABLE ACCESS BY INDEX ROWID BATCHED` for batched table access. A reverse key index can spread sequential inserts but limits ordinary key range scans.

[[Oracle_Quiz_Optimizer#56. Clustering factor|Try question 56]]
