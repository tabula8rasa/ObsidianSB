---
title: "Oracle Data Dictionary and Error Codes"
aliases:
  - "Oracle ORA error lookup"
tags:
  - oracle
  - sql
  - interview
---

# Oracle Data Dictionary and Error Codes

Use the error code to narrow the search. For example, if `ORDERS` raises `ORA-00942`, check the owner and current container before assuming that the table was dropped.

[[00_Oracle_Index|Oracle interview guide]]

## 80. Where to look up an object

Oracle exposes metadata through dictionary views and runtime information through dynamic performance views. PostgreSQL users can start with the analogy to `information_schema` and `pg_catalog`.

| View | What to check |
| --- | --- |
| `USER_TABLES` | Tables owned by the current user |
| `ALL_TAB_COLUMNS` | Columns in accessible tables and views |
| `USER_TAB_PARTITIONS` | Partitions of tables the user owns |
| `DBA_SEGMENTS` | Storage allocated to segments, with appropriate access |
| `V$` views | Current activity, cursors, waits and other runtime data |

[[Oracle_Quiz_Errors#80. Metadata|Try question 80]]

## 81. SQL and load failures

| Code | First check |
| --- | --- |
| `ORA-00942` | Missing or inaccessible table or view. Verify name, schema and privileges. |
| `ORA-01722` | Invalid number. Find the text being converted to a number. |
| `ORA-00001` | Unique key violation. Check the conflicting key. |
| `ORA-01555` | Snapshot too old. Check undo availability and query duration. |
| `ORA-12838` | In 19c, check for a prior parallel modification or direct-path insert on this object in the transaction. |
| `ORA-30926` | Unstable source set. Check whether a `MERGE` tries to update one target row twice. |
| `ORA-01427` | A single-row subquery returned multiple rows. Check the predicate and key. |

[[Oracle_Quiz_Errors#81. Ambiguous matches|Try question 81]]

## 82. Transactions and resource limits

| Code | First check |
| --- | --- |
| `ORA-08177` | Cannot serialize access. Look for a conflicting write since the transaction snapshot. |
| `ORA-01652` | Cannot extend a temporary segment. Check available space and spills. |
| `ORA-04036` | Program global area (PGA) usage exceeded the limit. Check memory use and concurrency. |
| `ORA-00054` | Resource busy. Check lock holders and wait policy. |
| `ORA-00060` | Deadlock. Find the cycle and compare lock acquisition order. |

[[Oracle_Quiz_Errors#82. Temporary space|Try question 82]]
