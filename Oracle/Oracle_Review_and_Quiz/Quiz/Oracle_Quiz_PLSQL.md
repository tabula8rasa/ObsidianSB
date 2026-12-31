---
title: "Oracle Quiz on PL/SQL Programming"
aliases:
  - "Oracle PL/SQL Programming Practice"
tags:
  - oracle
  - sql
  - interview
---

# Oracle Quiz on PL/SQL Programming

Choose a PL/SQL construct for batch processing, streaming or independent transactions, and predict whether stored code compiles.

[[00_Oracle_Index|Oracle interview guide]]

## 73. Package structure

Which parts make up a PL/SQL package that declares and implements public procedures?

- A. A specification and a body
- B. A body alone
- C. A table and an index
- D. A trigger and a sequence

> [!success]- Answer
> **A.** The specification exposes the interface and the body implements it. A package containing only declarations such as constants can omit the body. An anonymous block can call the package and handle exceptions.

[[Oracle_Review_PLSQL#73. Packages, blocks and exceptions|Review topic 73]]

## 74. Bulk processing

Which combination reduces row-by-row processing in PL/SQL?

- A. A cursor loop that commits every row
- B. `PRAGMA AUTONOMOUS_TRANSACTION`
- C. `DBMS_OUTPUT`
- D. `BULK COLLECT` and `FORALL`

> [!success]- Answer
> **D.** `BULK COLLECT` fetches batches and `FORALL` submits repeated writes in bulk. Both reduce context switches between PL/SQL and SQL.

[[Oracle_Review_PLSQL#74. BULK COLLECT and FORALL|Review topic 74]]

## 75. Transaction scope

What does `PRAGMA AUTONOMOUS_TRANSACTION` do?

- A. Runs a query in parallel
- B. Lets a routine run in an independently committed transaction
- C. Disables undo
- D. Enables two-phase commit

> [!success]- Answer
> **B.** The autonomous routine can commit independently of its caller. A separate feature, `RETURNING ... INTO`, returns column values from affected rows.

[[Oracle_Review_PLSQL#75. RETURNING INTO and autonomous transactions|Review topic 75]]

## 76. Collections

Which collection types does PL/SQL provide?

- A. tuple, list, set
- B. array, stack, queue
- C. nested table, varray, associative array
- D. vector, map, bag

> [!success]- Answer
> **C.** Nested tables and variable-size arrays (varrays) use numeric positions. Associative arrays can also use string keys.

[[Oracle_Review_PLSQL#76. Collections|Review topic 76]]

## 77. Streaming results

How does a pipelined table function supply results?

- A. It emits rows as they become available and can appear in `TABLE(...)`
- B. It returns only a `CLOB`
- C. It executes parallel data changes
- D. It works only outside packages

> [!success]- Answer
> **A.** `PIPE ROW` emits a row while the function continues working. A query can consume the rows through `TABLE(...)`.

[[Oracle_Review_PLSQL#77. Pipelined table functions|Review topic 77]]

## 78. Server files

Which package reads and writes files on the database server?

- A. `DBMS_OUTPUT`
- B. `DBMS_LOB`
- C. `DBMS_STATS`
- D. `UTL_FILE`

> [!success]- Answer
> **D.** `DBMS_OUTPUT` buffers output, `DBMS_LOB` manages large objects, `DBMS_STATS` handles statistics and `DBMS_PARALLEL_EXECUTE` splits work into parallel chunks.

[[Oracle_Review_PLSQL#78. Built-in packages|Review topic 78]]

## 79. Definer privileges

A procedure uses `AUTHID DEFINER`. Its owner has access to a referenced table only through a role. What happens to static SQL in the procedure?

- A. It compiles normally
- B. Compilation fails because the owner needs a direct grant
- C. It works only in Real Application Clusters
- D. The procedure automatically switches to `CURRENT_USER`

> [!success]- Answer
> **B.** Definer rights are the default. An interactive `SELECT` can succeed through a role while stored code fails to compile because the owner lacks a direct grant.

[[Oracle_Review_PLSQL#79. AUTHID DEFINER and CURRENT_USER|Review topic 79]]
