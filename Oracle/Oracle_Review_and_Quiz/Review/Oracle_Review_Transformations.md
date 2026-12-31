---
title: "Oracle SQL Transformations"
aliases:
  - "Oracle multitable inserts and SQL/JSON"
tags:
  - oracle
  - sql
  - interview
---

# Oracle SQL Transformations

Choose the operation by the shape of the input. Route each order to a table, expand a JSON array into rows, or search a sequence of orders for a pattern.

[[00_Oracle_Index|Oracle interview guide]]

## 21. INSERT ALL and INSERT FIRST

**`INSERT ALL` runs every matching branch.** `INSERT FIRST` stops at the first match. This distinction matters when extract, transform and load (ETL) rules overlap.

```sql
INSERT ALL
    WHEN amount > 100000 THEN
        INTO large_orders (id, amount)
        VALUES (id, amount)
    WHEN amount <= 100000 THEN
        INTO small_orders (id, amount)
        VALUES (id, amount)
SELECT id, amount
FROM staging_orders;
```

An order for exactly 100000 goes to `small_orders`. With these mutually exclusive conditions, both variants produce the same result.

[[Oracle_Quiz_Transformations#21. Multitable inserts|Try question 21]]

## 22. SQL/JSON and JSON_TABLE

When porting PostgreSQL `jsonb`, `jsonb_array_elements`, `->` and `->>` expressions to Oracle 19c, choose by the result you need.

| Result | Oracle function or condition |
| --- | --- |
| One scalar | `JSON_VALUE` |
| A JSON fragment | `JSON_QUERY` |
| A path match | `JSON_EXISTS` |
| Relational rows and columns | `JSON_TABLE` |

```sql
SELECT j.id, j.amount
FROM JSON_TABLE(
    '[{"id":1,"amount":100},
      {"id":2,"amount":200}]',
    '$[*]'
    COLUMNS (
        id NUMBER PATH '$.id',
        amount NUMBER PATH '$.amount'
    )
) j;
```

The path `$[*]` selects each array element. The query yields `(1, 100)` and `(2, 200)`, ready to join to relational data. This works well for API responses and other semistructured input.

[[Oracle_Quiz_Transformations#22. JSON arrays|Try question 22]]

## 23. MATCH_RECOGNIZE

From 12c, `MATCH_RECOGNIZE` finds patterns in ordered rows, such as event chains, boundaries between user sessions, state changes or transaction sequences.

- `PATTERN` specifies the sequence to seek.
- `DEFINE` sets the conditions for each pattern variable.
- `MEASURES` selects values to return.
- `AFTER MATCH SKIP` controls where the next search begins.

[[Oracle_Quiz_Transformations#23. Row patterns|Try question 23]]
