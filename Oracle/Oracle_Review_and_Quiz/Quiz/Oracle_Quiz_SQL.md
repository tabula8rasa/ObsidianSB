---
title: "Oracle Quiz on SQL Queries"
aliases:
  - "Oracle SQL Queries Practice"
tags:
  - oracle
  - sql
  - interview
---

# Oracle Quiz on SQL Queries

Translate PostgreSQL expressions into Oracle SQL and predict which rows each query returns.

[[00_Oracle_Index|Oracle interview guide]]

## 1. Literal expressions

Which query returns the number 1 in Oracle 19c?

- A. `SELECT 1`
- B. `SELECT 1 FROM DUAL`
- C. `VALUES (1)`
- D. `SELECT 1 FROM SYSTEM`

> [!success]- Answer
> **B.** Oracle 19c requires `FROM`. The one-row table `DUAL` supplies exactly one row. From 23ai onward, `SELECT 1` also works.

[[Oracle_Review_SQL#1. SELECT without FROM|Review topic 1]]

## 2. Limiting rows

Which clause returns the first ten rows in Oracle 12c or later?

- A. `LIMIT 10`
- B. `TOP 10`
- C. `FETCH FIRST 10 ROWS ONLY`
- D. `ROWS BETWEEN 1 AND 10`

> [!success]- Answer
> **C.** Use `FETCH FIRST ... ROWS ONLY` with a deterministic `ORDER BY` for repeatable results. Before 12c, use `WHERE ROWNUM <= 10` outside a sorted subquery.

[[Oracle_Review_SQL#2. LIMIT and FETCH FIRST|Review topic 2]]

## 3. Sorting and row numbers

What does `SELECT * FROM t WHERE ROWNUM <= 10 ORDER BY x` do?

- A. Sorts the table and returns the ten smallest values of `x`
- B. Takes up to ten rows in access order, then sorts them
- C. Raises an error
- D. Returns the ten largest values of `x`

> [!success]- Answer
> **B.** Oracle applies `ROWNUM` before sorting in the same query block. Sort inside a subquery and limit outside it, or use `ORDER BY x FETCH FIRST 10 ROWS ONLY`.

[[Oracle_Review_SQL#3. Why ROWNUM can return the wrong top ten|Review topic 3]]

## 4. Null handling

What does `NVL2(x, 'A', 'B')` return?

- A. `'A'` if `x` is null, otherwise `'B'`
- B. `'A'` if `x` is non-null, otherwise `'B'`
- C. `x` if non-null, otherwise `'A'`
- D. An unknown-function error

> [!success]- Answer
> **B.** The arguments are `NVL2(expr, if_present, if_null)`. Use `NVL` for a two-argument fallback. Standard `COALESCE` and `CASE` also work.

[[Oracle_Review_SQL#4. COALESCE, NVL, NVL2 and DECODE|Review topic 4]]

## 5. Set difference

Which Oracle 19c operator corresponds to PostgreSQL’s `EXCEPT`?

- A. `MINUS`
- B. `EXCLUDE`
- C. `SUBTRACT`
- D. `NOT IN ALL`

> [!success]- Answer
> **A.** `MINUS` returns distinct rows in the first result that are absent from the second.

[[Oracle_Review_SQL#5. EXCEPT and MINUS|Review topic 5]]

## 6. String aggregation

Which expression matches `string_agg(col, ',' ORDER BY col)`?

- A. `STRING_AGG(col, ',')`
- B. `GROUP_CONCAT(col)`
- C. `LISTAGG(col, ',') WITHIN GROUP (ORDER BY col)`
- D. `CONCAT_WS(',', col)`

> [!success]- Answer
> **C.** `LISTAGG` takes its sort order from `WITHIN GROUP (ORDER BY ...)`.

[[Oracle_Review_SQL#6. Ordered lists with LISTAGG|Review topic 6]]

## 7. Generating a series

Which query produces the integers 1 through 10 like `generate_series(1,10)`?

- A. `SELECT * FROM SERIES(1, 10)`
- B. `SELECT ROWNUM FROM DUAL`
- C. `SELECT * FROM GENERATE(10)`
- D. `SELECT LEVEL FROM DUAL CONNECT BY LEVEL <= 10`

> [!success]- Answer
> **D.** A hierarchical query over `DUAL` starts with `LEVEL = 1` and descends until the condition fails.

[[Oracle_Review_SQL#7. Generating rows with LEVEL|Review topic 7]]

## 8. Traversing hierarchies

Which syntax does Oracle provide for hierarchical queries?

- A. `START WITH ... CONNECT BY PRIOR ...`
- B. `WITH RECURSIVE ... UNION ALL`
- C. `HIERARCHY BY ...`
- D. `TREE WALK ...`

> [!success]- Answer
> **A.** `LEVEL` gives the depth and `SYS_CONNECT_BY_PATH` builds the path. Oracle also supports recursive `WITH` without the keyword `RECURSIVE`.

[[Oracle_Review_SQL#8. Trees with CONNECT BY PRIOR|Review topic 8]]

## 9. Midnight today

Which expression returns the database server’s current date at midnight?

- A. `CURRENT_DATE::date`
- B. `SYSDATE::date`
- C. `TRUNC(SYSDATE)`
- D. `NOW()`

> [!success]- Answer
> **C.** `TRUNC` removes the time component. Use `CAST` for type conversions and `TO_DATE` to parse text. Oracle 19c has no PostgreSQL-style `::` cast.

[[Oracle_Review_SQL#9. Current time and date casts|Review topic 9]]

## 10. Date arithmetic

What does `SYSDATE + 1` mean?

- A. One second from now
- B. One day from now
- C. The same date next month
- D. An error because a `DATE` cannot take a numeric offset

> [!success]- Answer
> **B.** A number added to a `DATE` counts days. Use `ADD_MONTHS` for calendar months and `MONTHS_BETWEEN` for a difference in months.

[[Oracle_Review_SQL#10. Day and month arithmetic|Review topic 10]]
