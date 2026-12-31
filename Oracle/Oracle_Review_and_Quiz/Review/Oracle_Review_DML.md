---
title: "Oracle Identifiers, Updates and Reporting Queries"
aliases:
  - "Oracle MERGE and query syntax"
tags:
  - oracle
  - sql
  - interview
---

# Oracle Identifiers, Updates and Reporting Queries

When porting an upsert, identify the **target row** and decide which source row should update it. A generated identifier alone cannot resolve duplicate source keys.

[[00_Oracle_Index|Oracle interview guide]]

## 11. Sequences and identity columns

PostgreSQL uses `serial` and `nextval('seq')`. In Oracle, request `seq.NEXTVAL` or define an identity column such as `id NUMBER GENERATED AS IDENTITY` (12c and later).

[[Oracle_Quiz_DML#11. Generated IDs|Try question 11]]

## 12. Mapping text, integers and booleans

Map PostgreSQL `text` to `VARCHAR2` for bounded strings or `CLOB` for large character objects. Choose an appropriate `NUMBER` precision for `int`. Oracle 23ai supports SQL `BOOLEAN`. Earlier releases supported booleans in PL/SQL.

[[Oracle_Quiz_DML#12. Column types|Try question 12]]

## 13. Updating from another table

In Oracle 19c, replace PostgreSQL `UPDATE ... FROM` with `MERGE` or a correlated subquery. With a subquery, guard against missing matches if unmatched rows must keep their values. Oracle 23ai added [direct joins in UPDATE](https://docs.oracle.com/en/database/oracle/oracle-database/23/sqlrf/UPDATE.html).

[[Oracle_Quiz_DML#13. Joined updates|Try question 13]]

## 14. Upserts with MERGE

For a PostgreSQL `INSERT ... ON CONFLICT` workflow, express the match explicitly. Assume one staging row per order ID.

```sql
MERGE INTO orders o
USING staging_orders s ON (o.id = s.id)
WHEN MATCHED THEN UPDATE SET o.amount = s.amount
WHEN NOT MATCHED THEN INSERT (id, amount) VALUES (s.id, s.amount);
```

Existing IDs get a new amount. New IDs create orders. Multiple updates to one target row can raise [ORA-30926](https://docs.oracle.com/en/error-help/db/ora-30926/).

[[Oracle_Quiz_DML#14. Upserts|Try question 14]]

## 15. Table aliases

Write `FROM t a` in Oracle 19c. Omit `AS` before the table alias. A column alias can still use `AS`.

[[Oracle_Quiz_DML#15. Table aliases|Try question 15]]

## 16. Identifier case

Oracle folds unquoted `orders` to `ORDERS`, PostgreSQL to `orders`. Double quotes preserve the spelling, so `"orders"` and unquoted `orders` can identify different Oracle tables.

[[Oracle_Quiz_DML#16. Identifier case|Try question 16]]

## 17. Legacy outer joins

In `a.id = b.id(+)`, the plus marks the optional side. Read this as `a LEFT JOIN b ON a.id = b.id`. Rows from `a` survive even when no row in `b` matches.

[[Oracle_Quiz_DML#17. Legacy joins|Try question 17]]

## 18. PIVOT and UNPIVOT

`PIVOT` turns category values into columns and aggregates the measures. `UNPIVOT` turns columns back into rows. Aggregation can discard detail, so the reverse operation cannot always reconstruct the input.

[[Oracle_Quiz_DML#18. Reshaping rows|Try question 18]]

## 19. KEEP and DENSE_RANK

`MAX(amount) KEEP (DENSE_RANK FIRST ORDER BY created_at)` takes the highest amount among rows tied for the earliest timestamp in a group. Use it when a grouped answer suffices and a window function would leave extra rows.

[[Oracle_Quiz_DML#19. Ranking and aggregation|Try question 19]]

## 20. Flashback Query

`SELECT * FROM orders AS OF TIMESTAMP :as_of` reads the earlier state without restoring the table. For ordinary undo-based history, Oracle must still have the required [[Oracle_MVCC|undo records]].

[[Oracle_Quiz_DML#20. Flashback Query|Try question 20]]
