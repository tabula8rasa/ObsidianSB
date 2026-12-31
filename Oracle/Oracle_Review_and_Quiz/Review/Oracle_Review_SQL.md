---
title: "Oracle SQL for PostgreSQL Users"
aliases:
  - "Oracle SQL syntax"
tags:
  - oracle
  - sql
  - interview
---

# Oracle SQL for PostgreSQL Users

Use Oracle 19c as the baseline when porting PostgreSQL queries. For top ten queries, check **when the database sorts the rows** before choosing a limit clause.

[[00_Oracle_Index|Oracle interview guide]]

## 1. SELECT without FROM

PostgreSQL accepts `SELECT 1`. Use `SELECT 1 FROM DUAL` in Oracle 19c. The one-row `DUAL` table is optional for this expression in 23ai.

[[Oracle_Quiz_SQL#1. Literal expressions|Try question 1]]

## 2. LIMIT and FETCH FIRST

Replace PostgreSQL `LIMIT 10` with `FETCH FIRST 10 ROWS ONLY` in Oracle 12c or later. Before 12c, use `WHERE ROWNUM <= 10`. Without a defined ordering, either approach can return any ten rows.

[[Oracle_Quiz_SQL#2. Limiting rows|Try question 2]]

## 3. Why ROWNUM can return the wrong top ten

`WHERE ROWNUM <= 10 ORDER BY x` takes the first ten rows encountered and sorts only those ten. To get the ten smallest values, **sort inside the subquery** and limit outside it.

```sql
SELECT *
FROM (SELECT * FROM t ORDER BY x, id)
WHERE ROWNUM <= 10;

SELECT * FROM t ORDER BY x, id FETCH FIRST 10 ROWS ONLY;
```

A unique `id` breaks ties when several rows share the same `x`.

[[Oracle_Quiz_SQL#3. Sorting and row numbers|Try question 3]]

## 4. COALESCE, NVL, NVL2 and DECODE

Both databases support `COALESCE` and `CASE`. Read the common Oracle alternatives as follows.

| Expression | Result |
| --- | --- |
| `NVL(x, 0)` | Zero if `x` is null, otherwise `x` |
| `NVL2(x, a, b)` | `a` if `x` has a value, otherwise `b` |
| `DECODE(x, 1, a, b)` | `a` for a match on 1, otherwise `b` |

[[Oracle_Quiz_SQL#4. Null handling|Try question 4]]

## 5. EXCEPT and MINUS

For distinct rows in the first result but absent from the second, translate PostgreSQL `EXCEPT` to Oracle 19c `MINUS`.

[[Oracle_Quiz_SQL#5. Set difference|Try question 5]]

## 6. Ordered lists with LISTAGG

Translate `string_agg(col, ',' ORDER BY id)` to `LISTAGG(col, ',') WITHIN GROUP (ORDER BY id)`. The order inside `WITHIN GROUP` determines the sequence of items.

[[Oracle_Quiz_SQL#6. String aggregation|Try question 6]]

## 7. Generating rows with LEVEL

For a positive integer `N`, `SELECT LEVEL FROM DUAL CONNECT BY LEVEL <= N` produces the values 1 through `N`, like `generate_series(1, N)`.

[[Oracle_Quiz_SQL#7. Generating a series|Try question 7]]

## 8. Trees with CONNECT BY PRIOR

Translate a PostgreSQL `WITH RECURSIVE` traversal with `START WITH` for roots and `CONNECT BY PRIOR` for parent links. Oracle also supports recursive `WITH` without the `RECURSIVE` keyword.

```sql
SELECT id, LEVEL, SYS_CONNECT_BY_PATH(id, '/') AS path
FROM nodes
START WITH parent_id IS NULL
CONNECT BY PRIOR id = parent_id;
```

For root 1 and child 7, the child has `LEVEL` 2 and path `/1/7`.

[[Oracle_Quiz_SQL#8. Traversing hierarchies|Try question 8]]

## 9. Current time and date casts

Oracle `SYSDATE` gives the database host's current date and time. PostgreSQL `now()` uses the transaction start time. Use `TRUNC(SYSDATE)` for midnight, `TO_DATE` with a format mask to parse text, and `CAST` for explicit conversions. Oracle 19c has no PostgreSQL `::date` shorthand.

[[Oracle_Quiz_SQL#9. Midnight today|Try question 9]]

## 10. Day and month arithmetic

For an Oracle `DATE`, adding 1 adds a day. Compare `SYSDATE + 1` with PostgreSQL `date + interval '1 day'`. Use `ADD_MONTHS` to shift a date by calendar months and `MONTHS_BETWEEN` to measure the difference in months.

[[Oracle_Quiz_SQL#10. Date arithmetic|Try question 10]]
