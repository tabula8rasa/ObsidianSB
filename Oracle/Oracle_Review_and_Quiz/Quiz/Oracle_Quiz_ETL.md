---
title: "Oracle Quiz on Data Loading and ETL"
aliases:
  - "Oracle Data Loading and ETL Practice"
tags:
  - oracle
  - sql
  - interview
---

# Oracle Quiz on Data Loading and ETL

Choose Oracle tools for extract, transform and load (ETL) jobs, from creating partitions to handling rejected rows.

[[00_Oracle_Index|Oracle interview guide]]

## 65. Automatic partitions

Which range-based strategy automatically creates partitions as new values arrive beyond the current range?

- A. Range
- B. Hash
- C. Reference
- D. Interval

> [!success]- Answer
> **D.** Interval partitioning extends a range scheme on demand. Other strategies include list, hash, composite and reference partitioning.

[[Oracle_Review_ETL#65. Partitioning choices|Review topic 65]]

## 66. Publishing staged data

Which statement can swap a staging table’s data with a partition without copying each row?

- A. `ALTER TABLE t EXCHANGE PARTITION p WITH TABLE stg`
- B. `INSERT /*+ APPEND */ ... SELECT`
- C. `TRUNCATE PARTITION`
- D. `MERGE`

> [!success]- Answer
> **A.** The exchange swaps metadata. Validation and index maintenance can still take time. `TRUNCATE PARTITION` removes a partition’s data, and `UPDATE GLOBAL INDEXES` maintains global indexes during supported operations.

[[Oracle_Review_ETL#66. EXCHANGE PARTITION and global indexes|Review topic 66]]

## 67. Materialized views

What does a typical log-based `REFRESH FAST` need?

- A. `NOLOGGING` mode
- B. A bitmap index
- C. Materialized view logs on base tables
- D. An external table

> [!success]- Answer
> **C.** Materialized view logs track changes on base tables. Refresh timing can be `ON COMMIT` or `ON DEMAND`. `COMPLETE` rebuilds the result. Query rewrite can route a suitable query to the view.

[[Oracle_Review_ETL#67. Materialized views|Review topic 67]]

## 68. File loading

Which tools most closely match Greenplum’s `gpfdist` and `gpload` for loading files?

- A. `DBMS_SCHEDULER`
- B. External tables and SQL*Loader
- C. GoldenGate
- D. `TKPROF`

> [!success]- Answer
> **B.** External tables use access drivers such as `ORACLE_LOADER` and `ORACLE_DATAPUMP`. Data Pump export and import use `expdp` and `impdp`.

[[Oracle_Review_ETL#68. File loads and exports|Review topic 68]]

## 69. Rejected rows

Which clause lets `INSERT ... SELECT` log eligible row errors and continue?

- A. `EXCEPTIONS INTO err_table`
- B. `ON ERROR CONTINUE`
- C. `SAVE EXCEPTIONS`
- D. `LOG ERRORS INTO err$_orders (...) REJECT LIMIT UNLIMITED`

> [!success]- Answer
> **D.** Create the error table first with `DBMS_ERRLOG.CREATE_ERROR_LOG`. Use `ORA_ERR_TAG$` to identify the batch. A direct-path `INSERT` cannot log unique violations row by row. `SAVE EXCEPTIONS` belongs to `FORALL`.

[[Oracle_Review_ETL#69. Logging rejected rows with LOG ERRORS|Review topic 69]]

## 70. Scheduled jobs

Which package manages Oracle jobs and chains?

- A. `DBMS_SCHEDULER`
- B. `UTL_FILE`
- C. `DBMS_LOB`
- D. `DBMS_ERRLOG`

> [!success]- Answer
> **A.** `DBMS_SCHEDULER` runs scheduled jobs and combines dependent steps into chains.

[[Oracle_Review_ETL#70. Scheduling jobs and chains|Review topic 70]]

## 71. Python clients

Which Python driver succeeds `cx_Oracle`?

- A. `oracle-py`
- B. `python-oracledb`
- C. `pyoracle`
- D. `ora-connect`

> [!success]- Answer
> **B.** Bind by position or name with `:1` or `:name`. Use `executemany` for batch inserts and tune `arraysize` for reads.

[[Oracle_Review_ETL#71. Python clients|Review topic 71]]

## 72. Replication

Which Oracle product supports replication and change data capture (CDC)?

- A. `TKPROF`
- B. RMAN
- C. GoldenGate
- D. `DBMS_XPLAN`

> [!success]- Answer
> **C.** GoldenGate captures and replicates changes. Oracle Data Integrator (ODI) and Informatica are common ETL tools.

[[Oracle_Review_ETL#72. Replication and change data capture|Review topic 72]]
