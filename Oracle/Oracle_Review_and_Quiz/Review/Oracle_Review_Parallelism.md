---
title: "Oracle Parallel Execution and Memory"
aliases:
  - "Oracle PX and partition pruning"
tags:
  - oracle
  - sql
  - interview
---

# Oracle Parallel Execution and Memory

Check how much work each parallel worker receives before requesting more workers. If one worker gets 80% of the rows, it can dominate the elapsed time.

[[00_Oracle_Index|Oracle interview guide]]

## 57. From Greenplum Motion to Oracle PX

Oracle parallel execution (PX) moves rows between process sets. Use these Greenplum analogies to read a plan.

| Greenplum | Oracle |
| --- | --- |
| Query dispatcher | Query coordinator (QC) |
| Segment worker | PX server |
| Redistribute Motion | `PX SEND HASH` |
| Broadcast Motion | `PX SEND BROADCAST` |
| Gather Motion | `PX SEND QC` |
| Data skew | Uneven distribution among PX servers |

[[Oracle_Quiz_Parallelism#57. Greenplum comparison|Try question 57]]

## 58. Degree of parallelism and worker count

`PX COORDINATOR` directs execution. `PX BLOCK ITERATOR` divides table blocks among workers. `PX SEND` and `PX RECEIVE` connect producers to consumers. A degree of parallelism (DOP) of 8 can use **16 PX servers** when two sets of eight run concurrently.

[[Oracle_Quiz_Parallelism#58. Worker counts|Try question 58]]

## 59. Finding skew with V$PQ_TQSTAT

After a parallel query, inspect the table queue statistics in the same session.

```sql
SELECT *
FROM V$PQ_TQSTAT;
```

Compare rows and bytes among workers with the same role in the same queue. If one receives 80% of the data, raising DOP alone will not fix the skew. Check the distribution key and join strategy. `PQ_DISTRIBUTE` can influence row distribution for a parallel join.

[[Oracle_Quiz_Parallelism#59. Uneven workload|Try question 59]]

## 60. Partition pruning

Static pruning determines eligible partitions when Oracle builds the plan. Dynamic pruning determines them at runtime, for example from a bind value.

| Plan entry | Interpretation |
| --- | --- |
| `PARTITION RANGE SINGLE` | One partition |
| `PARTITION RANGE ITERATOR` | Iterate over a selected range |
| `PARTITION RANGE ALL` | All partitions |
| `PSTART` and `PSTOP` | First and last partitions accessed |
| `KEY` | Runtime determination |

[[Oracle_Quiz_Parallelism#60. Partition pruning|Try question 60]]

## 61. Partition-wise joins

If both tables use compatible partitioning on the join key, Oracle can join matching partition pairs without redistributing both full inputs. This exploits the same data locality that helps Greenplum avoid expensive Motion operations.

[[Oracle_Quiz_Parallelism#61. Partition-wise joins|Try question 61]]

## 62. SGA, PGA and TEMP

PostgreSQL uses `work_mem` and Greenplum distributes memory among operators. In Oracle, distinguish shared instance memory from the memory available to an individual operation.

- The **system global area (SGA)** includes the shared pool and buffer cache.
- The **program global area (PGA)** belongs to a process. `PGA_AGGREGATE_TARGET` is an instance-wide target.
- A work area supplies memory for a sort, hash join or aggregation.
- Temporary segments in the `TEMP` tablespace can absorb work that spills to disk.

[[Oracle_Quiz_Parallelism#62. Sorts and joins|Try question 62]]

## 63. Diagnosing a hash join spill

| Work area mode | What happens |
| --- | --- |
| Optimal | Processing fits in memory |
| One pass | An extra pass uses disk |
| Multi-pass | Repeated passes use disk |

```sql
SELECT
    sql_id,
    operation_type,
    last_execution,
    last_memory_used,
    last_tempseg_size
FROM v$sql_workarea;
```

For a hash join writing heavily to `TEMP`, check input sizes, cardinality estimates, available memory and DOP. `ORA-01652` indicates failure to allocate temporary space. `ORA-04036` indicates that PGA use exceeded a configured limit.

[[Oracle_Quiz_Parallelism#63. Work area modes|Try question 63]]

## 64. Database Resource Manager

A resource plan assigns rules to consumer groups. These can govern execution priority, CPU shares, parallel server limits, parallel statement queuing and how long statements can wait for resources. Check the active plan and group alongside `PARALLEL_SERVERS_TARGET` and `PARALLEL_DEGREE_POLICY`.

[[Oracle_Quiz_Parallelism#64. Resource allocation|Try question 64]]
