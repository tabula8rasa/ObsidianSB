---
title: "Oracle PL/SQL for Data Engineers"
aliases:
  - "Oracle PL/SQL packages and bulk operations"
tags:
  - oracle
  - sql
  - interview
---

# Oracle PL/SQL for Data Engineers

When SQL succeeds interactively but fails inside stored code, check the owner's direct privileges. For slow loops, count the calls between PL/SQL and SQL.

[[00_Oracle_Index|Oracle interview guide]]

## 73. Packages, blocks and exceptions

PL/SQL is Oracle's procedural extension to SQL. A package specification declares the public interface. The body implements it and can hold private helpers. An anonymous block runs without creating a named program unit. Its `EXCEPTION` section handles failures raised in the executable section.

[[Oracle_Quiz_PLSQL#73. Package structure|Try question 73]]

## 74. BULK COLLECT and FORALL

Use `BULK COLLECT` to fetch rows into collections and `FORALL` to submit a data modification for many elements at once. This reduces repeated calls between the SQL and PL/SQL engines. Bound fetch sizes with `LIMIT` when the result is large.

[[Oracle_Quiz_PLSQL#74. Bulk processing|Try question 74]]

## 75. RETURNING INTO and autonomous transactions

`RETURNING ... INTO` captures values from changed rows, such as an inserted identifier. `PRAGMA AUTONOMOUS_TRANSACTION` gives a routine its own transaction. A committed log entry in that routine survives rollback of the caller.

[[Oracle_Quiz_PLSQL#75. Transaction scope|Try question 75]]

## 76. Collections

| Collection | Useful property |
| --- | --- |
| Nested table | Variable size, can become sparse after deletion |
| Varray | Ordered array with a declared maximum size |
| Associative array | Lookup by integer or string key |

[[Oracle_Quiz_PLSQL#76. Collections|Try question 76]]

## 77. Pipelined table functions

A pipelined table function can emit results with `PIPE ROW` as it processes input. A SQL consumer can start receiving rows before the function finishes building the full result.

[[Oracle_Quiz_PLSQL#77. Streaming results|Try question 77]]

## 78. Built-in packages

| Package | Purpose |
| --- | --- |
| `DBMS_OUTPUT` | Buffer diagnostic messages for a client |
| `UTL_FILE` | Read and write files in permitted directories |
| `DBMS_LOB` | Work with large objects |
| `DBMS_STATS` | Manage optimizer statistics |
| `DBMS_PARALLEL_EXECUTE` | Divide work into chunks for parallel processing |

[[Oracle_Quiz_PLSQL#78. Server files|Try question 78]]

## 79. AUTHID DEFINER and CURRENT_USER

`AUTHID DEFINER` is the default and uses the owner's rights. `AUTHID CURRENT_USER` uses the invoker's rights at runtime. This example declares an invoker-rights procedure with an empty body.

```sql
CREATE OR REPLACE PROCEDURE process_orders
AUTHID CURRENT_USER
AS
BEGIN
    NULL;
END;
/
```

**Compilation is a separate check.** For static SQL referencing another schema's table, the owner generally needs a direct grant. A role can make an interactive `SELECT` work while compilation of a definer-rights procedure still fails.

[[Oracle_Quiz_PLSQL#79. Definer privileges|Try question 79]]
