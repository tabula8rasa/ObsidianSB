---
title: "Oracle Quiz on Dictionary Views and Error Codes"
aliases:
  - "Oracle Dictionary Views and Error Codes Practice"
tags:
  - oracle
  - sql
  - interview
---

# Oracle Quiz on Dictionary Views and Error Codes

Find object metadata and distinguish similar Oracle failures by the operation that caused them.

[[00_Oracle_Index|Oracle interview guide]]

## 80. Metadata

Where would you look for Oracle equivalents of `information_schema` and `pg_catalog`?

- A. The `DUAL` table
- B. The recycle bin
- C. `USER_TABLES`, `ALL_TAB_COLUMNS`, `DBA_SEGMENTS` and `V$...` views
- D. Only Automatic Workload Repository reports

> [!success]- Answer
> **C.** `USER_` views cover owned objects, `ALL_` views cover accessible objects and `DBA_` views provide a wider administrative view. `USER_TAB_PARTITIONS` lists partitions and `V$` views expose runtime state.

[[Oracle_Review_Errors#80. Where to look up an object|Review topic 80]]

## 81. Ambiguous matches

Which error can `MERGE` raise when two source rows both try to change the same target row?

- A. `ORA-30926`
- B. `ORA-01427`
- C. `ORA-00942`
- D. `ORA-01722`

> [!success]- Answer
> **A.** `ORA-30926` can indicate an unstable source set. Compare `ORA-01427` for multiple rows in a scalar subquery, `ORA-00942` for a missing or inaccessible table or view, `ORA-01722` for an invalid number, `ORA-00001` for a uniqueness violation, `ORA-01555` for an old snapshot and `ORA-12838` for access after a direct-path insert before commit in 19c.

[[Oracle_Review_Errors#81. SQL and load failures|Review topic 81]]

## 82. Temporary space

Which error indicates that Oracle could not extend a temporary segment in `TEMP`?

- A. `ORA-08177`
- B. `ORA-00054`
- C. `ORA-04036`
- D. `ORA-01652`

> [!success]- Answer
> **D.** `ORA-08177` indicates a serialization conflict, `ORA-04036` a program global area memory limit breach, `ORA-00054` a busy resource and `ORA-00060` a deadlock.

[[Oracle_Review_Errors#82. Transactions and resource limits|Review topic 82]]
