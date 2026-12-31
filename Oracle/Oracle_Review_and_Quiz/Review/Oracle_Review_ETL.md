---
title: "Oracle ETL and Bulk Loads"
aliases:
  - "Oracle partition exchange and error logging"
tags:
  - oracle
  - sql
  - interview
---

# Oracle ETL and Bulk Loads

For extract, transform and load (ETL) jobs, decide how to validate incoming rows before publishing them. A staging table separates loading and error handling from the final switch into a reporting table.

[[00_Oracle_Index|Oracle interview guide]]

## 65. Partitioning choices

Use range for ordered boundaries, list for named categories and hash to distribute keys. Composite partitioning combines methods. Interval partitioning creates new partitions automatically beyond a boundary. Reference partitioning follows the parent table through a foreign key.

[[Oracle_Quiz_ETL#65. Automatic partitions|Try question 65]]

## 66. EXCHANGE PARTITION and global indexes

Load and validate a compatible staging table, then use `ALTER TABLE t EXCHANGE PARTITION p WITH TABLE stg ...`. The operation swaps segments without copying every row. Validation and index maintenance can still take time.

**`TRUNCATE PARTITION` discards the partition's data.** Consider `UPDATE GLOBAL INDEXES` when planning partition maintenance so dependent indexes remain usable.

[[Oracle_Quiz_ETL#66. Publishing staged data|Try question 66]]

## 67. Materialized views

`REFRESH COMPLETE` recomputes the result. `REFRESH FAST` applies changes when eligible, often using materialized view logs. Choose `ON COMMIT` for freshness at commit time or `ON DEMAND` to schedule the work. Query rewrite can direct eligible queries to the stored result.

[[Oracle_Quiz_ETL#67. Materialized views|Try question 67]]

## 68. File loads and exports

| Need | Oracle tool |
| --- | --- |
| Query external files as tables | External tables with `ORACLE_LOADER` or `ORACLE_DATAPUMP` |
| Load records into tables | SQL*Loader (`sqlldr`) |
| Export or import data and metadata | Data Pump (`expdp` and `impdp`) |

Greenplum users may recognize parts of the `gpfdist` and `gpload` workflow in external tables and SQL*Loader.

[[Oracle_Quiz_ETL#68. File loading|Try question 68]]

## 69. Logging rejected rows with LOG ERRORS

For an ordinary insert, let supported row errors go to a separate table while valid rows load. Create the error table once, then label each batch.

```sql
BEGIN
    DBMS_ERRLOG.CREATE_ERROR_LOG('ORDERS');
END;
/

INSERT INTO orders (id, amount)
SELECT id, amount
FROM staging_orders
LOG ERRORS INTO err$_orders ('batch_001')
REJECT LIMIT UNLIMITED;
```

Inspect the error code, message and batch tag after the load.

```sql
SELECT
    ORA_ERR_NUMBER$,
    ORA_ERR_MESG$,
    ORA_ERR_TAG$
FROM err$_orders;
```

`ORA_ERR_TAG$` identifies `batch_001`. `REJECT LIMIT UNLIMITED` applies only to errors eligible for logging. A unique constraint violation during a direct-path insert can still fail the statement. PostgreSQL has no direct built-in equivalent for an ordinary `INSERT ... SELECT`.

[[Oracle_Quiz_ETL#69. Rejected rows|Try question 69]]

## 70. Scheduling jobs and chains

Use `DBMS_SCHEDULER` to schedule jobs. A chain can start validation after loading and allow publication only if validation succeeds.

[[Oracle_Quiz_ETL#70. Scheduled jobs|Try question 70]]

## 71. Python clients

`python-oracledb` succeeds `cx_Oracle`. Use positional (`:1`) or named (`:name`) binds, `executemany` for batch writes and `arraysize` to tune fetch batches.

[[Oracle_Quiz_ETL#71. Python clients|Try question 71]]

## 72. Replication and change data capture

Oracle GoldenGate supports change data capture (CDC) and replication. Oracle Data Integrator (ODI) and Informatica can orchestrate extraction, transformation and loading.

[[Oracle_Quiz_ETL#72. Replication|Try question 72]]
